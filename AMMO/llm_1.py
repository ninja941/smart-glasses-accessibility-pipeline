import os
import json
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate

# from .agents.seed.prompt import *
from agents.solver.prompt import *
from agents.solver.instructions import *
from agents.reviewer.prompt import *
from agents.refiner.prompt import *
# from .agents.seed.examples import *
from agents.solver.examples import *
# from .agents.evaluator.prompt import *
# from .agents.baseline.examples import *
# from .agents.baseline.prompt import *

load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=True)


class MultiAgent:
    def __init__(self) -> None:
        self.model = "gpt-4o"

        self.solver_prompt = solver_prompt
        self.reviewer_prompt = reviewer_prompt
        self.refiner_prompt = refiner_prompt

        # Few-shot for solver
        self.solver_input = solver_input
        self.solver_output = solver_output

        # LLMs (structured outputs)
        self.solver_llm = ChatOpenAI(model=self.model, temperature=0).with_structured_output(
            solver_json_schema
            # If you still see schema warnings, uncomment:
            # , method="function_calling"
        )

        self.reviewer_llm = ChatOpenAI(model=self.model, temperature=0).with_structured_output(
            reviewer_json_schema
            # If you still see schema warnings, uncomment:
            # , method="function_calling"
        )

        self.refiner_llm = ChatOpenAI(model=self.model, temperature=0).with_structured_output(
            solver_json_schema
            # If you still see schema warnings, uncomment:
            # , method="function_calling"
        )

    def create_fewshot_prompt(self, examples, messages) -> FewShotChatMessagePromptTemplate:
        example_prompt = ChatPromptTemplate.from_messages(messages)
        return FewShotChatMessagePromptTemplate(example_prompt=example_prompt, examples=examples)

    # -----------------------------
    # SOLVER
    # -----------------------------
    def get_solver_response(self, doc_payload: dict):
        examples = [{"input": self.solver_input, "output": self.solver_output}]
        messages = [("human", "{input}"), ("ai", "{output}")]
        few_shot_prompt = self.create_fewshot_prompt(examples, messages)

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.solver_prompt),
                few_shot_prompt,
                ("human", "{input}"),
            ]
        )

        chain = prompt | self.solver_llm
        return chain.invoke({"input": json.dumps(doc_payload, ensure_ascii=False)})

    # -----------------------------
    # REVIEWER
    # -----------------------------
    def get_reviewer_response(self, doc_payload: dict, solver_output_obj):
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.reviewer_prompt),
                ("human", "{input_thread}"),
                ("human", "{input}"),
            ]
        )

        chain = prompt | self.reviewer_llm
        return chain.invoke(
            {
                "input_thread": json.dumps(doc_payload, ensure_ascii=False),
                "input": json.dumps(solver_output_obj, ensure_ascii=False),
            }
        )

    # -----------------------------
    # REFINER
    # -----------------------------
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

    # -----------------------------
    # LOOP (logs solver + reviewer + refiner each iter)
    # Returns:
    # - final_out: final solver score report (after last refinement if needed)
    # - final_reviewer_out: final reviewer report for final_out
    # - history: per-iteration log containing solver/reviewer/refiner outputs + PR/OR
    # -----------------------------
    def reviewer_refiner_loop(self, doc_payload: dict, pr_thresh=0.8, or_thresh=0.8, max_iters=3):
        history = []

        current_out = self.get_solver_response(doc_payload)

        for i in range(max_iters):
            reviewer_out = self.get_reviewer_response(doc_payload, current_out)
            report = reviewer_out["response"][0]
            pr_score = float(report.get("pr_score", 0.0))
            or_score = float(report.get("or_score", 0.0))

            print(f"[iter {i}] PR={pr_score:.2f}, OR={or_score:.2f}")

            iter_record = {
                "iter": i,
                "pr_score": pr_score,
                "or_score": or_score,
                "solver_output": current_out,
                "reviewer_output": reviewer_out,
                "refiner_output": None,
            }

            # stop if thresholds met
            if pr_score >= pr_thresh and or_score >= or_thresh:
                history.append(iter_record)
                return current_out, reviewer_out, history

            # refine
            refined_out = self.get_refined_response(doc_payload, current_out, reviewer_out)
            iter_record["refiner_output"] = refined_out
            history.append(iter_record)

            # next iteration
            current_out = refined_out

        # if max_iters reached, do a final reviewer check on the last output
        final_reviewer_out = self.get_reviewer_response(doc_payload, current_out)
        return current_out, final_reviewer_out, history


if __name__ == "__main__":
    sample = {
        "doc_id": "demo-02",
        "domain": "assembly",
        "steps": [
            "Insert D into A, and then connect A and B with 4pcs M, connect A and C with 4pcs M.",
            "Install E on the B.",
            "Using 4pcs N to install F on the A.",
        ],
    }

    pr_thresh = 0.8
    or_thresh = 0.8
    max_iters = 3

    agent = MultiAgent()
    final_out, final_reviewer_out, history = agent.reviewer_refiner_loop(
        sample, pr_thresh=pr_thresh, or_thresh=or_thresh, max_iters=max_iters
    )

    print("\n================ FINAL REFINER OUTPUT (FINAL SCORE REPORT) ================\n")
    print(json.dumps(final_out, indent=2, ensure_ascii=False))

    print("\n================ FINAL REVIEWER OUTPUT (FINAL PR/OR CHECK) ================\n")
    print(json.dumps(final_reviewer_out, indent=2, ensure_ascii=False))

    out_path = "multiagent_outputs.txt"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("=============== MULTIAGENT ITERATION LOG ===============\n\n")
        f.write(
            json.dumps(
                {
                    "doc_id": sample.get("doc_id"),
                    "domain": sample.get("domain"),
                    "thresholds": {"pr_thresh": pr_thresh, "or_thresh": or_thresh},
                    "max_iters": max_iters,
                    "num_iterations_logged": len(history),
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        f.write("\n\n")

        for h in history:
            f.write(f"================ ITER {h['iter']} ================\n")
            f.write(f"PR={h['pr_score']:.4f}, OR={h['or_score']:.4f}\n\n")

            f.write("---- SOLVER OUTPUT (scoring JSON evaluated this iter) ----\n")
            f.write(json.dumps(h["solver_output"], indent=2, ensure_ascii=False))
            f.write("\n\n")

            f.write("---- REVIEWER OUTPUT (PR/OR + feedback/actions) ----\n")
            f.write(json.dumps(h["reviewer_output"], indent=2, ensure_ascii=False))
            f.write("\n\n")

            if h["refiner_output"] is not None:
                f.write("---- REFINER OUTPUT (new scoring JSON for next iter) ----\n")
                f.write(json.dumps(h["refiner_output"], indent=2, ensure_ascii=False))
                f.write("\n\n")

        f.write("\n" + "=" * 78 + "\n")
        f.write("FINAL OUTPUTS\n")
        f.write("=" * 78 + "\n\n")

        f.write("FINAL REFINER OUTPUT (this is the final scoring JSON)\n")
        f.write("-" * 78 + "\n")
        f.write(json.dumps(final_out, indent=2, ensure_ascii=False))
        f.write("\n\n")

        f.write("FINAL REVIEWER OUTPUT (final PR/OR + actions/feedback)\n")
        f.write("-" * 78 + "\n")
        f.write(json.dumps(final_reviewer_out, indent=2, ensure_ascii=False))
        f.write("\n")

    print(f"\nWrote iteration log to: {out_path}\n")
    
# import os
# import json
# from dotenv import load_dotenv
# from langchain_openai import ChatOpenAI
# from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate

# # from .agents.seed.prompt import *
# from agents.solver.prompt import *
# from agents.solver.instructions import *
# from agents.reviewer.prompt import *
# from agents.refiner.prompt import *
# # from .agents.seed.examples import *
# from agents.solver.examples import *
# # from .agents.evaluator.prompt import *
# # from .agents.baseline.examples import *
# # from .agents.baseline.prompt import *

# load_dotenv()

# def double_curly_braces(s: str) -> str:
#     return s.replace("{", "{{").replace("}", "}}")

# def clean_and_parse_json(raw: str):
#     raw = raw.strip()
#     start = raw.find("{")
#     end = raw.rfind("}")
#     if start == -1 or end == -1 or end <= start:
#         raise ValueError("No JSON object detected.")
#     return json.loads(raw[start : end + 1])

# class MultiAgent:
#     def __init__(self) -> None:

#         self.model = "gpt-4o"

#         self.solver_prompt = solver_prompt
#         self.solver_input = solver_input
#         self.solver_output = solver_output

#         self.reviewer_prompt = reviewer_prompt
#         self.reviewer_json_schema = reviewer_json_schema

#         self.refiner_prompt = refiner_prompt

#         # LLMs
#         self.solver_llm = ChatOpenAI(model=self.model, temperature=0).with_structured_output(
#             solver_json_schema,
#         )

#         self.reviewer_llm = ChatOpenAI(model=self.model, temperature=0).with_structured_output(
#             self.reviewer_json_schema,
#         )

#         self.refiner_llm = ChatOpenAI(model=self.model, temperature=0).with_structured_output(
#             solver_json_schema,
#         )

#     def create_fewshot_prompt(self, examples, messages) -> FewShotChatMessagePromptTemplate:
#         example_prompt = ChatPromptTemplate.from_messages(messages)
#         return FewShotChatMessagePromptTemplate(example_prompt=example_prompt, examples=examples)

#     def get_solver_response(self, doc_payload: dict):

#         examples = [{"input": self.solver_input, "output": self.solver_output}]
#         messages = [("human", "{input}"), ("ai", "{output}")]
#         few_shot_prompt = self.create_fewshot_prompt(examples, messages)

#         prompt = ChatPromptTemplate.from_messages(
#             [
#                 ("system", self.solver_prompt),
#                 few_shot_prompt,
#                 ("human", "{input}"),
#             ]
#         )

#         chain = prompt | self.solver_llm

#         solver_input_str = json.dumps(doc_payload, ensure_ascii=False)
#         result = chain.invoke({"input": solver_input_str})
#         return result

#     def get_reviewer_response(self, doc_payload: dict, solver_output_obj):

#         prompt = ChatPromptTemplate.from_messages(
#             [
#                 ("system", self.reviewer_prompt),
#                 ("human", "{input_thread}"),
#                 ("human", "{input}"),
#             ]
#         )

#         chain = prompt | self.reviewer_llm

#         input_thread_str = json.dumps(doc_payload, ensure_ascii=False)
#         solver_output_str = json.dumps(solver_output_obj, ensure_ascii=False)
#         feedback = chain.invoke({"input_thread": input_thread_str, "input": solver_output_str})
#         return feedback
    
#     def get_refined_response(self, doc_payload: dict, solver_output_obj, reviewer_feedback_obj):
#         prompt = ChatPromptTemplate.from_messages([
#             ("system", self.refiner_prompt),
#             ("human", "{input_thread}"),
#             ("human", "{solver_output}"),
#             ("human", "{reviewer_feedback}")
#         ])

#         chain = prompt | self.refiner_llm  

#         input_thread_str = json.dumps(doc_payload, ensure_ascii=False)
#         solver_output_str = json.dumps(solver_output_obj, ensure_ascii=False)
#         reviewer_feedback_str = json.dumps(reviewer_feedback_obj, ensure_ascii=False)

#         refined = chain.invoke({
#             "input_thread": input_thread_str,
#             "solver_output": solver_output_str,
#             "reviewer_feedback": reviewer_feedback_str
#         })
#         return refined
    
#     def reviewer_refiner_loop(self, solver_input, solver_output, reviewer_feedback):

#         for item in reviewer_feedback:
#             pr_score = item.get('pr_score', 0)
#             or_score = item.get('or_score', 0)

#             low_score =  False

#             if pr_score < 0.8 or or_score < 0.8:
#                 print(f"Flagged Question: {item['question']}")
#                 print(f"Reason: PR score = {pr_score}, OR score = {or_score} (One or both are below 0.8)")
#                 low_score = True
#                 break

#         if low_score == False:
#             return solver_output
        
#         else:
#             refiner_output = self.get_refined_response(solver_input, solver_output, double_curly_braces(str(reviewer_feedback)))
#             print(f"refiner_output:\n{refiner_output}")
#             print("---"*50)
 
#             reviewer_feedback = self.get_reviewer_response(solver_input=solver_input, solver_output=double_curly_braces(str(refiner_output)))

#             print(f"updated_reviewer_feedback:\n{reviewer_feedback}")
#             print("---"*50)
            
#             return self.reviewer_refiner_loop(solver_input, refiner_output, reviewer_feedback)


# if __name__ == "__main__":

#     # sample = {
#     #     "doc_id": "demo-01",
#     #     "domain": "kitchen",
#     #     "steps": [
#     #         "Bring a large pot of water to a rolling boil. Add salt.",
#     #         "Add pasta to the boiling water and stir immediately to prevent sticking. Cook according to package instructions until al dente, then drain and set aside.",
#     #         "Heat butter in a pan. Add minced garlic and sauté.",
#     #         "Add flour to the pan and stir continuously to form a smooth roux.",
#     #         "Slowly pour in milk while whisking to prevent lumps. Continue stirring until the sauce thickens to a smooth, creamy consistency.",
#     #         "Season the white sauce with salt, black pepper, and herbs. Add grated cheese and stir until melted. Add the cooked pasta to the white sauce and toss gently over low heat until the pasta is evenly coated.",
#     #     ],
#     # }

#     sample = {
#             "doc_id": "demo-02",
#             "domain": "assembly",
#             "steps": [
#                 "Insert D into A, and then connect A and B with 4pcs M, connect A and C with 4pcs M.",
#                 "Install E on the B.",
#                 "Using 4pcs N to install F on the A.",
#             ],
#         }

#     agent = MultiAgent()

#     print("before Solver...")
#     solver_out = agent.get_solver_response(sample)
#     solver_str = json.dumps(solver_out, indent=2, ensure_ascii=False)
#     print("After Solver...")

#     print("Before Reviwer...")
#     reviewer_out = agent.get_reviewer_response(sample, solver_out)
#     reviewer_str = json.dumps(reviewer_out, indent=2, ensure_ascii=False)
#     print("After Reviwer...")

#     print("Before Refiner...")
#     refiner_out = agent.get_refined_response(sample, solver_out, reviewer_out)
#     refiner_str = json.dumps(refiner_out, indent=2, ensure_ascii=False)
#     print("After Refiner...")


#     out_path = "multiagent_outputs.txt"
#     with open(out_path, "w", encoding="utf-8") as f:
#         f.write("================ SOLVER OUTPUT ================\n\n")
#         f.write(solver_str)
#         f.write("\n\n================ REVIEWER OUTPUT ================\n\n")
#         f.write(reviewer_str)
#         f.write("\n\n================ REFINER OUTPUT ================\n\n")
#         f.write(refiner_str)
#         f.write("\n")


#         # # solver_output = self.get_solver_response(double_curly_braces(forum_data))

#         # print("Initial Solver's Output:")
#         # print(solver_output)

#         # reviewer_feedback = self.get_reviewer_response(solver_input=seed_output, solver_output=solver_output)
#         # print("Initial Reviewer's Feedback:")

#         # print(reviewer_feedback)

#         # refiner_output = self.reviewer_refiner_loop(solver_input, solver_output, reviewer_feedback)

#         # return refiner_output