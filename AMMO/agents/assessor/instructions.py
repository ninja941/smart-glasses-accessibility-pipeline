json_instructions = """
Instructions for Generating Correct JSON Responses

1. Adhere Strictly to JSON Syntax Rules:
   - Ensure all keys are enclosed in double quotes (`"`).
   - All string values must also be enclosed in double quotes.
   - Numbers, booleans (`true`/`false`), and `null` should not be enclosed in quotes.

2. Escape Special Characters:
   - Use a backslash (`\\`) to escape special characters inside strings.

3. Output ONLY valid JSON. No markdown fences. No commentary outside JSON.

4. Do not invent keys. Do not omit required keys.

5. Never return double curly braces. Follow standard JSON format.
"""
