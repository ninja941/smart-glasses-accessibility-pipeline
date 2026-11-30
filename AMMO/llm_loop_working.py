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
    """Return (PR, OR, min(PR,OR), PR+OR)."""
    r = reviewer_out["response"][0]
    pr = float(r.get("pr_score", 0.0))
    orr = float(r.get("or_score", 0.0))
    return pr, orr


def is_strictly_better(old_key, new_key, eps=1e-3):
    pr_old, or_old = old_key
    pr_new, or_new = new_key

    nondecrease = (pr_new >= pr_old - eps) and (or_new >= or_old - eps)
    strict = (pr_new > pr_old + eps) or (or_new > or_old + eps)
    return nondecrease and strict

def stable_signature(obj) -> str:
    """Canonical JSON string for cycle detection."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


class MultiAgent:
    def __init__(self) -> None:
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
    def get_reviewer_response(self, doc_payload: dict, solver_output_obj):
        prompt = ChatPromptTemplate.from_messages(
            [("system", self.reviewer_prompt), ("human", "{input_thread}"), ("human", "{input}")]
        )
        chain = prompt | self.reviewer_llm
        return chain.invoke(
            {
                "input_thread": json.dumps(doc_payload, ensure_ascii=False),
                "input": json.dumps(solver_output_obj, ensure_ascii=False),
            }
        )

    # ---------- REFINER ----------
    def get_refined_response(self, doc_payload: dict, solver_output_obj, reviewer_feedback_obj):
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.refiner_prompt),
                ("human", "{input_thread}"),
                ("human", "{solver_output}"),
                ("human", "{reviewer_feedback}"),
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
    ):
        

        history = []
        seen = set()

        # Start with solver output
        current_out = self.get_solver_response(doc_payload)
        current_rev = self.get_reviewer_response(doc_payload, current_out)
        current_key = acceptance_key(current_rev)

        for i in range(max_iters):
            pr, orr = current_key
            print(f"[iter {i}] PR={pr:.3f}, OR={orr:.3f}")

            # Log current state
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

            # Stop if cycle detected (same JSON again)
            sig = stable_signature(current_out)
            if sig in seen:
                record["decision"] = "stop"
                record["stop_reason"] = "cycle_detected"
                history.append(record)
                break
            seen.add(sig)

            # Propose refined candidate
            cand_out = self.get_refined_response(doc_payload, current_out, current_rev)
            cand_rev = self.get_reviewer_response(doc_payload, cand_out)
            cand_key = acceptance_key(cand_rev)

            pr2, or2 = cand_key
            record["candidate"] = {
                "pr": pr2,
                "or": or2,
                "refiner_output": cand_out,
                "reviewer_output": cand_rev,
            }

            # Monotone acceptance gate
            if is_strictly_better(current_key, cand_key, eps=eps):
                record["decision"] = "accept"
                history.append(record)
                current_out, current_rev, current_key = cand_out, cand_rev, cand_key
            else:
                record["decision"] = "reject"
                record["stop_reason"] = "no_improvement"
                history.append(record)
                break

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
                        "num_records": len(history),
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
            f.write("\n\n")

            for rec in history:
                f.write(f"================ ITER {rec['iter']} ================\n")
                f.write(
                    f"CURRENT: PR={rec['current']['pr']:.4f}, OR={rec['current']['or']:.4f} "                )
                f.write(f"DECISION: {rec['decision']}\n")
                if rec["stop_reason"]:
                    f.write(f"STOP_REASON: {rec['stop_reason']}\n")
                f.write("\n---- CURRENT SOLVER OUTPUT ----\n")
                f.write(json.dumps(rec["current"]["solver_output"], indent=2, ensure_ascii=False))
                f.write("\n\n---- CURRENT REVIEWER OUTPUT ----\n")
                f.write(json.dumps(rec["current"]["reviewer_output"], indent=2, ensure_ascii=False))
                f.write("\n\n")

                if rec["candidate"] is not None:
                    f.write(
                        f"CANDIDATE: PR={rec['candidate']['pr']:.4f}, OR={rec['candidate']['or']:.4f}"
                    )
                    f.write("\n---- CANDIDATE REFINER OUTPUT ----\n")
                    f.write(json.dumps(rec["candidate"]["refiner_output"], indent=2, ensure_ascii=False))
                    f.write("\n\n---- CANDIDATE REVIEWER OUTPUT ----\n")
                    f.write(json.dumps(rec["candidate"]["reviewer_output"], indent=2, ensure_ascii=False))
                    f.write("\n\n")

            # Final section
            final_pr, final_or = acceptance_key(current_rev)
            f.write("\n" + "=" * 78 + "\n")
            f.write("FINAL OUTPUTS\n")
            f.write("=" * 78 + "\n\n")
            f.write(
                f"FINAL SCORES: PR={final_pr:.4f}, OR={final_or:.4f}\n\n"
            )
            f.write("\n\nFINAL REVIEWER OUTPUT\n")
            f.write("-" * 78 + "\n")
            f.write(json.dumps(current_rev, indent=2, ensure_ascii=False))
            f.write("\n")
            f.write("FINAL REFINER OUTPUT (FINAL SCORING JSON)\n")
            f.write("-" * 78 + "\n")
            f.write(json.dumps(current_out, indent=2, ensure_ascii=False))
            

        return current_out, current_rev, history


if __name__ == "__main__":
    # sample = {
    #     "doc_id": "demo-02",
    #     "domain": "assembly",
    #     "steps": [
    #         "Insert D into A, and then connect A and B with 4pcs M, connect A and C with 4pcs M.",
    #         "Install E on the B.",
    #         "Using 4pcs N to install F on the A.",
    #     ],
    # }

#     sample = {
#     "doc_id": "demo-01",
#     "domain": "kitchen",
#     "steps": [
#         "Bring a large pot of water to a rolling boil. Add salt.",
#         "Add pasta to the boiling water and stir immediately to prevent sticking. Cook according to package instructions until al dente, then drain and set aside.",
#         "Heat butter in a pan. Add minced garlic and sauté.",
#         "Add flour to the pan and stir continuously to form a smooth roux.",
#         "Slowly pour in milk while whisking to prevent lumps. Continue stirring until the sauce thickens to a smooth, creamy consistency.",
#         "Season the white sauce with salt, black pepper, and herbs. Add grated cheese and stir until melted. Add the cooked pasta to the white sauce and toss gently over low heat until the pasta is evenly coated.",
#     ],
# }

    sample = {
    "doc_id": "demo-02",
    "domain": "accessibility-hardware",
    "steps": [
        "Push the On/Off switch to the right to turn on the keyboard. Two short vibrations indicate that the keyboard has powered on.",
        "Wait for the keyboard to enter pairing mode. Pairing mode is indicated automatically after power-on.",
        "Open your phone’s Bluetooth settings and select the Hable One from the list of available devices.",
        "After the device connects successfully, the Hable One will vibrate once, indicating that it is ready to use.",
        "Note that the Hable One can remember up to five devices and will attempt to connect to the most recently used device first.",
        "If the last used device is not found, the keyboard will attempt to connect to the next device in its saved list until a connection is made.",
        "Be aware that there is currently no way to manually choose which saved device the keyboard connects to.",
        "Understand that the keyboard supports both Android mode and iOS mode, which are set automatically the first time you connect to a device.",
        "If you later pair the keyboard with a different type of device, manually switch modes by holding all six dots to enter the Hable menu.",
        "Within the Hable menu, hold dot 1 to switch to Android mode or hold dot 2 to switch to iOS mode."
    ],
    }

    agent = MultiAgent()

    final_out, final_review, history = agent.reviewer_refiner_loop(
        sample,
        pr_thresh=0.8,
        or_thresh=0.8,
        max_iters=10,
        eps=1e-3,
        out_path="Loop_multiagent_outputs.txt",
    )