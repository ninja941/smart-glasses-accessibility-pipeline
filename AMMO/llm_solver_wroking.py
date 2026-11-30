import os
from pathlib import Path
from dotenv import load_dotenv
import json
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, FewShotChatMessagePromptTemplate

# your project utils (must already exist like in your reference)
# from .utils import clean_and_parse_json, double_curly_braces

# from .agents.seed.prompt import *
from agents.solver.prompt import *
from agents.solver.instructions import *
# from .agents.refiner.prompt import *
from agents.reviewer.prompt import *
# from .agents.seed.examples import *
from agents.solver.examples import *
# from .agents.evaluator.prompt import *
# from .agents.baseline.examples import *
# from .agents.baseline.prompt import *

def double_curly_braces(s: str) -> str:
    return s.replace("{", "{{").replace("}", "}}")

def clean_and_parse_json(raw: str):
    # minimal robust parse: find first '{'...' }' block
    raw = raw.strip()
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object detected.")
    return json.loads(raw[start:end+1])

load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=True)

class MultiAgent:

    def __init__(self) -> None:
        self.model = "gpt-4o"

        self.solver_prompt = solver_prompt
        self.solver_input = solver_input
        self.solver_output = solver_output

        self.reviewer_prompt = reviewer_prompt
        self.reviewer_json_schema = reviewer_json_schema

        # LLM
        self.solver_llm = ChatOpenAI(model=self.model, temperature=0)
        self.solver_llm = self.solver_llm.with_structured_output(solver_json_schema)

        self.reviewer_llm = ChatOpenAI(model=self.model, temperature=0)
        self.reviewer_llm.with_structured_output(self.reviewer_json_schema)

    def format_response(self, response):
        try:
            # Get the actual content depending on type
            if hasattr(response, 'content'):
                raw = response.content
            elif isinstance(response, str):
                raw = response
            else:
                raise ValueError("Unsupported response type")

            cleaned_json = clean_and_parse_json(raw.strip())
        except ValueError as e:
            print("Error:", e)
            cleaned_json = None

        return cleaned_json

    
    def create_fewshot_prompt(self, examples, messages) -> FewShotChatMessagePromptTemplate:

        example_prompt =  ChatPromptTemplate.from_messages(messages)

        few_shot_prompt = FewShotChatMessagePromptTemplate(
            example_prompt=example_prompt,
            examples=examples,
        )

        return few_shot_prompt

    def get_solver_response(self, seed_output):

        examples = [{"input": self.solver_input, "output": self.solver_output}]
        messages = [("human", "{input}"), ("ai", "{output}")]
        few_shot_prompt = self.create_fewshot_prompt(examples, messages)

        prompt = ChatPromptTemplate.from_messages([
                ("system", self.solver_prompt),
                few_shot_prompt,
                ("human", "{input}"),
                ])
        
        few_shot_structured_llm = prompt | self.solver_llm
        response = few_shot_structured_llm.invoke({"input": seed_output})
        return response
    
    def get_reviewer_response(self, solver_input, solver_output):

        prompt = ChatPromptTemplate.from_messages([
                ("system", self.reviewer_prompt),
                ("human", "{input_thread}"),
                ("human", "{input}"),
                ])
        
        few_shot_structured_llm = prompt | self.reviewer_llm
        feedback = few_shot_structured_llm.invoke({"input_thread": solver_input, "input": solver_output})

        return self.format_response(feedback)



if __name__ == "__main__":

    sample = {
    "doc_id": "demo-01",
    "domain": "kitchen",
    "steps": [
        "Bring a large pot of water to a rolling boil. Add salt.",
        "Add pasta to the boiling water and stir immediately to prevent sticking. Cook according to package instructions until al dente, then drain and set aside.",
        "Heat butter in a pan. Add minced garlic and sauté.",
        "Add flour to the pan and stir continuously to form a smooth roux.",
        "Slowly pour in milk while whisking to prevent lumps. Continue stirring until the sauce thickens to a smooth, creamy consistency.",
        "Season the white sauce with salt, black pepper, and herbs. Add grated cheese and stir until melted. Add the cooked pasta to the white sauce and toss gently over low heat until the pasta is evenly coated.",
    ],
}


    # sample = {
    #         "doc_id": "demo-02",
    #         "domain": "assembly",
    #         "steps": [
    #             "Insert D into A, and then connect A and B with 4pcs M, connect A and C with 4pcs M.",
    #             "Install E on the B.",
    #             "Using 4pcs N to install F on the A.",
    #         ],
    #     }
    

    agent = MultiAgent()
    out = agent.get_solver_response(sample)

    print("Solver Output:")
    print(out)