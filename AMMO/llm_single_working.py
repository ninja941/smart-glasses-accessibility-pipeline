import os
import json
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate

from agents.solver.prompt import *
from agents.solver.instructions import *
from agents.reviewer.prompt import *
from agents.refiner.prompt import *
from agents.solver.examples import *
from agents.refiner.examples import *

load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=True)

def acceptance_key(reviewer_out: dict):
    """Return (PR, OR)."""
    r = reviewer_out["response"][0]
    pr = float(r.get("pr_score", 0.0))
    orr = float(r.get("or_score", 0.0))
    return pr, orr


def is_strictly_better(old_key, new_key, eps=1e-3):
    """Monotone gate: non-decrease in both, strict improve in at least one."""
    pr_old, or_old = old_key
    pr_new, or_new = new_key
    nondecrease = (pr_new >= pr_old - eps) and (or_new >= or_old - eps)
    strict = (pr_new > pr_old + eps) or (or_new > or_old + eps)
    return nondecrease and strict


def stable_signature(obj) -> str:
    """Canonical JSON string for cycle detection."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


def collect_action_memory(history):
    """
    Collect prior reviewer actions from ACCEPTED candidates only.
    The reviewer will re-check these actions in future iterations.
    """
    mem = []
    for rec in history:
        if rec.get("decision") == "accept" and rec.get("candidate"):
            ro = rec["candidate"]["reviewer_output"]["response"][0]
            mem.append(
                {
                    "iter": rec["iter"],
                    "pr": rec["candidate"]["pr"],
                    "or": rec["candidate"]["or"],
                    "actions": ro.get("actions", []),
                }
            )
    return mem


class MultiAgent:
    def __init__(self) -> None:
        # NOTE: keep your chosen model; change here if desired.
        self.model = "gpt-4o"

        self.solver_prompt = solver_prompt
        self.reviewer_prompt = reviewer_prompt
        self.refiner_prompt = refiner_prompt

        self.solver_input = solver_input
        self.solver_output = solver_output

        # Structured-output LLMs
        self.solver_llm = ChatOpenAI(model=self.model, temperature=0).with_structured_output(
            solver_json_schema
        )
        self.reviewer_llm = ChatOpenAI(model=self.model, temperature=0).with_structured_output(
            reviewer_json_schema
        )
        self.refiner_llm = ChatOpenAI(model=self.model, temperature=0).with_structured_output(
            solver_json_schema
        )

    def create_fewshot_prompt(self, examples, messages) -> FewShotChatMessagePromptTemplate:
        example_prompt = ChatPromptTemplate.from_messages(messages)
        return FewShotChatMessagePromptTemplate(example_prompt=example_prompt, examples=examples)

    # ---------- SOLVER ----------
    def get_solver_response(self, doc_payload: dict):
        examples = [{"input": self.solver_input, "output": self.solver_output}]
        messages = [("human", "{input}"), ("ai", "{output}")]
        few_shot = self.create_fewshot_prompt(examples, messages)

        prompt = ChatPromptTemplate.from_messages(
            [("system", self.solver_prompt), few_shot, ("human", "{input}")]
        )
        chain = prompt | self.solver_llm
        return chain.invoke({"input": json.dumps(doc_payload, ensure_ascii=False)})

    # ---------- REVIEWER ----------
    def get_reviewer_response(self, doc_payload: dict, solver_output_obj, action_memory=None):
        """
        Provide ACTION_MEMORY so the Reviewer can re-check prior actions
        and avoid flip-flopping.
        """
        if action_memory is None:
            action_memory = []

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.reviewer_prompt),
                ("human", "INPUT_DOC:\n{input_thread}"),
                ("human", "SOLVER_OUTPUT:\n{input}"),
                ("human", "ACTION_MEMORY (prior reviewer actions to re-check):\n{action_memory}"),
            ]
        )
        chain = prompt | self.reviewer_llm
        return chain.invoke(
            {
                "input_thread": json.dumps(doc_payload, ensure_ascii=False),
                "input": json.dumps(solver_output_obj, ensure_ascii=False),
                "action_memory": json.dumps(action_memory, ensure_ascii=False),
            }
        )

    # ---------- REFINER ----------
    def get_refined_response(self, doc_payload: dict, solver_output_obj, reviewer_feedback_obj):
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.refiner_prompt),
                ("human", "INPUT_DOC:\n{input_thread}"),
                ("human", "SOLVER_OUTPUT:\n{solver_output}"),
                ("human", "REVIEWER_OUTPUT:\n{reviewer_feedback}"),
            ]
        )
        chain = prompt | self.refiner_llm
        return chain.invoke(
            {
                "input_thread": json.dumps(doc_payload, ensure_ascii=False),
                "solver_output": json.dumps(solver_output_obj, ensure_ascii=False),
                "reviewer_feedback": json.dumps(reviewer_feedback_obj, ensure_ascii=False),
            }
        )

    def reviewer_refiner_loop(
        self,
        doc_payload: dict,
        pr_thresh=0.8,
        or_thresh=0.8,
        max_iters=10,
        eps=1e-3,
        out_path="Loop_multiagent_outputs.txt",
        num_candidates=3,   # try multiple refinements per iteration
        max_stagnant_iters=3,  # stop after N iterations with no improvement
    ):
        history = []

        # We only cycle-detect on ACCEPTED outputs (otherwise you "cycle" just by failing to improve)
        accepted_seen = set()

        # Start with solver output
        current_out = self.get_solver_response(doc_payload)
        current_rev = self.get_reviewer_response(
            doc_payload, current_out, action_memory=collect_action_memory(history)
        )
        current_key = acceptance_key(current_rev)

        stagnant = 0

        for i in range(max_iters):
            pr, orr = current_key
            print(f"[iter {i}] PR={pr:.3f}, OR={orr:.3f}")

            record = {
                "iter": i,
                "current": {
                    "pr": pr,
                    "or": orr,
                    "solver_output": current_out,
                    "reviewer_output": current_rev,
                },
                "candidate": None,
                "decision": None,
                "stop_reason": None,
            }

            # Stop if threshold reached
            if pr >= pr_thresh and orr >= or_thresh:
                record["decision"] = "stop"
                record["stop_reason"] = "threshold_reached"
                history.append(record)
                break

            # Cycle detect only on accepted outputs
            sig = stable_signature(current_out)
            if sig in accepted_seen:
                record["decision"] = "stop"
                record["stop_reason"] = "cycle_detected_on_accepted"
                history.append(record)
                break

            # Build action memory from accepted history
            action_memory = collect_action_memory(history)

            # --- Generate multiple candidates, pick best by reviewer scores ---
            best = None  # {"out":..., "rev":..., "key":..., "pr":..., "or":...}
            for _ in range(max(1, int(num_candidates))):
                cand_out = self.get_refined_response(doc_payload, current_out, current_rev)
                cand_rev = self.get_reviewer_response(
                    doc_payload, cand_out, action_memory=action_memory
                )
                cand_key = acceptance_key(cand_rev)

                if best is None:
                    best = {"out": cand_out, "rev": cand_rev, "key": cand_key}
                else:
                    # choose the one that is strictly better than current best, or higher sum if tie-ish
                    if is_strictly_better(best["key"], cand_key, eps=eps):
                        best = {"out": cand_out, "rev": cand_rev, "key": cand_key}
                    else:
                        # fallback tie-breaker: PR+OR
                        pr_b, or_b = best["key"]
                        pr_c, or_c = cand_key
                        if (pr_c + or_c) > (pr_b + or_b) + eps:
                            best = {"out": cand_out, "rev": cand_rev, "key": cand_key}

            cand_out, cand_rev, cand_key = best["out"], best["rev"], best["key"]
            pr2, or2 = cand_key

            record["candidate"] = {
                "pr": pr2,
                "or": or2,
                "refiner_output": cand_out,
                "reviewer_output": cand_rev,
            }

            # Acceptance gate
            if is_strictly_better(current_key, cand_key, eps=eps):
                record["decision"] = "accept"
                history.append(record)

                # Mark accepted output signature for cycle detection
                accepted_seen.add(sig)

                # Move forward
                current_out, current_rev, current_key = cand_out, cand_rev, cand_key
                stagnant = 0
            else:
                record["decision"] = "reject"
                record["stop_reason"] = "no_improvement"
                history.append(record)
                stagnant += 1

                # Don't break immediately; allow a few attempts to escape local failures
                if stagnant >= max_stagnant_iters:
                    break
                else:
                    # Keep current_out/current_rev, try again next loop
                    continue

        # Write log file
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("=============== REVIEWER–REFINER LOOP ===============\n\n")
            f.write(
                json.dumps(
                    {
                        "doc_id": doc_payload.get("doc_id"),
                        "domain": doc_payload.get("domain"),
                        "thresholds": {"pr_thresh": pr_thresh, "or_thresh": or_thresh},
                        "max_iters": max_iters,
                        "eps": eps,
                        "num_candidates": num_candidates,
                        "max_stagnant_iters": max_stagnant_iters,
                        "num_records": len(history),
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
            f.write("\n\n")

            for rec in history:
                f.write(f"================ ITER {rec['iter']} ================\n")
                f.write(f"CURRENT: PR={rec['current']['pr']:.4f}, OR={rec['current']['or']:.4f} ")
                f.write(f"DECISION: {rec['decision']}\n")
                if rec["stop_reason"]:
                    f.write(f"STOP_REASON: {rec['stop_reason']}\n")

                f.write("\n---- CURRENT SOLVER OUTPUT ----\n")
                f.write(json.dumps(rec["current"]["solver_output"], indent=2, ensure_ascii=False))
                f.write("\n\n---- CURRENT REVIEWER OUTPUT ----\n")
                f.write(json.dumps(rec["current"]["reviewer_output"], indent=2, ensure_ascii=False))
                f.write("\n\n")

                if rec["candidate"] is not None:
                    f.write(f"CANDIDATE: PR={rec['candidate']['pr']:.4f}, OR={rec['candidate']['or']:.4f}")
                    f.write("\n---- CANDIDATE REFINER OUTPUT ----\n")
                    f.write(json.dumps(rec["candidate"]["refiner_output"], indent=2, ensure_ascii=False))
                    f.write("\n\n---- CANDIDATE REVIEWER OUTPUT ----\n")
                    f.write(json.dumps(rec["candidate"]["reviewer_output"], indent=2, ensure_ascii=False))
                    f.write("\n\n")

            final_pr, final_or = acceptance_key(current_rev)
            f.write("\n" + "=" * 78 + "\n")
            f.write("FINAL OUTPUTS\n")
            f.write("=" * 78 + "\n\n")
            f.write(f"FINAL SCORES: PR={final_pr:.4f}, OR={final_or:.4f}\n\n")

            f.write("FINAL REVIEWER OUTPUT\n")
            f.write("-" * 78 + "\n")
            f.write(json.dumps(current_rev, indent=2, ensure_ascii=False))
            f.write("\n\n")

            f.write("FINAL REFINER OUTPUT (FINAL SCORING JSON)\n")
            f.write("-" * 78 + "\n")
            f.write(json.dumps(current_out, indent=2, ensure_ascii=False))
            f.write("\n")

        return current_out, current_rev, history


if __name__ == "__main__":
    # sample = {
    #     "doc_id": "demo-02",
    #     "domain": "accessibility-hardware",
    #     "steps": [
    #         "Push the On/Off switch to the right to turn on the keyboard. Two short vibrations indicate that the keyboard has powered on.",
    #         "Wait for the keyboard to enter pairing mode. Pairing mode is indicated automatically after power-on.",
    #         "Open your phone’s Bluetooth settings and select the Hable One from the list of available devices.",
    #         "After the device connects successfully, the Hable One will vibrate once, indicating that it is ready to use.",
    #         "Note that the Hable One can remember up to five devices and will attempt to connect to the most recently used device first.",
    #         "If the last used device is not found, the keyboard will attempt to connect to the next device in its saved list until a connection is made.",
    #         "Be aware that there is currently no way to manually choose which saved device the keyboard connects to.",
    #         "Understand that the keyboard supports both Android mode and iOS mode, which are set automatically the first time you connect to a device.",
    #         "If you later pair the keyboard with a different type of device, manually switch modes by holding all six dots to enter the Hable menu.",
    #         "Within the Hable menu, hold dot 1 to switch to Android mode or hold dot 2 to switch to iOS mode.",
    #     ],
    # }

    sample = {
                "doc_id": "demo-02",
                "domain": "assembly",
                "steps": [
                    "Insert D into A, and then connect A and B with 4pcs M, connect A and C with 4pcs M.",
                    "Install E on the B.",
                    "Using 4pcs N to install F on the A.",
                ],
            }
    agent = MultiAgent()

    final_out, final_review, history = agent.reviewer_refiner_loop(
        sample,
        pr_thresh=0.8,
        or_thresh=0.8,
        max_iters=10,
        eps=1e-3,
        out_path="Loop2_multiagent_outputs.txt",
        num_candidates=3,
        max_stagnant_iters=3,
    )