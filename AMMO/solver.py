import os
import json
from pathlib import Path
from typing import Any, Dict, List
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=True)
if not os.getenv("OPENAI_API_KEY"):
    raise RuntimeError("OPENAI_API_KEY is not set. Add it to the project root .env file.")

SOLVER_PROMPT = """
You are a solver whose tasks is to score the operationalizability the given DIY task's instructions for blind users.

INPUT:
You will receive a JSON object containing:
- doc_id: string
- domain: string
- steps: ordered list of steps

TASK:
1) Treat the input as an ordered instruction document I=(s1,...,sT).
2) For each step (st), provide the stepwise score based on the following parameters:
   Φ(st) = {phi_goal, phi_act, phi_select, phi_params, phi_fb}
3) After the step-wise score, compute instruction-level properties Ψ(I) over all the instructions:
   Ψ(I) = {L_resume, D_cons}
4) Return ONLY valid JSON in the EXACT format below. No extra keys. No markdown.

Below are the rules for stepwise score: 

You have to consider the following five paramters for the stepwise scores.

A) Goal Clarity: This determines completely the step states an accurate, self-contained summary in terms of before (precondition/state), during (intended action/transition),
and after (postcondition/outcome). For this, you need to first see if the step explicitly mentions this or not. 

Rubric:
1: Missing BEFORE/DURING/AFTER; vague/irrelevant.
2: Only one of BEFORE/DURING/AFTER present.
3: Two present but at least one is vague/underspecified.
4: All three present but one ambiguous/not checkable.
5: All three present and specific; AFTER concrete (preferably non-visual verification).

B) Atomic Actions phi_act_score = 1/N
- Extract phi_act as list of atomic action verbs.
- N = number of atomic actions. Score = 1/N. If none, N=1 => score=1.0.

C) Sensory Conversion phi_select_score
- Identify perceptual cue spans; label each "VIS" or "NV".
- Score = n_NV/(n_NV+n_VIS). If no cues, score=1.0.

D) Parameter Boundedness phi_params_score (NO FIXED TYPES)
- Infer required parameter types for THIS step (domain- and step-dependent).
- List bounded parameters found (with evidence).
- required_count = len(required_params)
- bounded_count = number of required params that are explicitly bounded
- phi_params_score = bounded_count/required_count; if required_count=0 set to 1.0.

E) Verification Feedback & Recovery D4_fb ∈ {0,1}
- stop_condition_present, verification_present, recovery_present (all must be explicit & non-visual).
- D4_fb = 1 iff all three true else 0.

------------------------------------------------------------
GUIDE-LEVEL SCORING
------------------------------------------------------------

1) Resumability L_resume ∈ {1,2,3,4,5}
2) Cross-step Reference Consistency:
- R_total, U_bad
- D_cons = 1 - U_bad/R_total (if R_total=0 => 1.0)
- pass_fail = "Pass" iff U_bad=0 else "Fail"

------------------------------------------------------------
OUTPUT FORMAT (MUST MATCH EXACTLY)
------------------------------------------------------------

{
  "doc_id": "<string>",
  "steps": [
    {
      "step_index": <int>,
      "step_text": "<string>",
      "phi_goal": "<string>",
      "phi_act": ["<verb>", "..."],
      "phi_select_spans": [{"span":"<text>","label":"VIS|NV"}, ...],
      "phi_params": {
        "required_params": ["<type>", "..."],
        "bounded_params": [{"type":"<type>","value":"<value>","evidence":"<quote>"}, ...]
      },
      "phi_fb": {
        "stop_condition_present": <true|false>,
        "verification_present": <true|false>,
        "recovery_present": <true|false>
      },
      "scores": {
        "L_goal": <1..5>,
        "phi_act_score": <float>,
        "phi_select_score": <float>,
        "phi_params_score": <float>,
        "D4_fb": <0|1>
      }
    }
  ],
  "guide": {
    "L_resume": <1..5>,
    "R_total": <int>,
    "U_bad": <int>,
    "D_cons": <float>,
    "pass_fail": "Pass|Fail"
  },
  "aggregates": {
    "mean_L_goal": <float>,
    "mean_phi_act": <float>,
    "mean_phi_select": <float>,
    "mean_phi_params": <float>,
    "mean_D4_fb": <float>
  }
}

Input: {input}
"""


def escape_prompt_except_input(prompt: str) -> str:
    escaped = prompt.replace("{", "{{").replace("}", "}}")
    escaped = escaped.replace("{{input}}", "{input}")
    return escaped

def normalize_instruction_json(instruction_json: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(instruction_json, dict):
        raise TypeError("instruction_json must be a dict")

    doc_id = str(instruction_json.get("doc_id", "unknown"))
    steps_in = instruction_json.get("steps", [])
    if not isinstance(steps_in, list) or len(steps_in) == 0:
        raise ValueError("instruction_json['steps'] must be a non-empty list")

    steps_out: List[Dict[str, Any]] = []
    for i, s in enumerate(steps_in, start=1):
        if isinstance(s, str):
            steps_out.append({"step_index": i, "step_text": s.strip()})
        elif isinstance(s, dict):
            idx = int(s.get("step_index", i))
            txt = s.get("step_text", s.get("text", ""))
            steps_out.append({"step_index": idx, "step_text": str(txt).strip()})
        else:
            steps_out.append({"step_index": i, "step_text": str(s).strip()})

    out = dict(instruction_json)
    out["doc_id"] = doc_id
    out["steps"] = steps_out
    return out

class SolverAgent:
    def __init__(self, model: str = "gpt-4o", temperature: float = 0.0):
        self.llm = ChatOpenAI(model=model, temperature=temperature)
        safe_prompt = escape_prompt_except_input(SOLVER_PROMPT)
        self.prompt = ChatPromptTemplate.from_template(safe_prompt)
        self.chain = self.prompt | self.llm

    def score_raw(self, instruction_json: Dict[str, Any]) -> str:
        normalized = normalize_instruction_json(instruction_json)
        payload = {"input": json.dumps(normalized, ensure_ascii=False)}
        resp = self.chain.invoke(payload)
        return resp.content  # raw string exactly as the model returned

if __name__ == "__main__":
    solver = SolverAgent(model="gpt-4o", temperature=0.0)

    sample = {
        "doc_id": "demo-01",
        "domain": "kitchen",
        "steps": [
            "Preheat oven to 350ºF. Prepare two 9-inch cake pans by spraying with baking spray or buttering and lightly flouring.",
            "Add flour, sugar, cocoa powder, baking powder, baking soda and salt to a large bowl. Whisk through to combine well.",
            "Add milk, vegetable oil, eggs, and vanilla to flour mixture and mix together on medium speed until well combined. Reduce speed and carefully add boiling water to the cake batter until well combined.",
            "Distribute cake batter evenly between the prepared cake pans. Bake for 30--35 minutes, until a toothpick inserted in the center comes out clean.",
        ],
    }

    raw = solver.score_raw(sample)
    print(raw)