
json_instructions = """
Instructions for Generating Correct JSON Responses

1. Adhere Strictly to JSON Syntax Rules:
   - Ensure all keys are enclosed in double quotes (`"`).
   - All string values must also be enclosed in double quotes.
   - Numbers, booleans (`true`/`false`), and `null` should not be enclosed in quotes.

2. Escape Special Characters:
   - Use a backslash (`\`) to escape special characters inside strings, such as:
     - Double quotes (`"`) → `\"`
     - Backslashes (`\`) → `\\`
     - Newlines (`\n`)
   - Ensure these characters do not break the JSON structure.

3. Validate JSON Format:
   - Parse the JSON using a JSON validator before returning it. If validation fails, fix the issues and revalidate.
   - Only return valid JSON objects or arrays.

4. Include Commas Between Elements:
   - When creating arrays or objects, ensure elements are properly separated by commas:
     {{
       "key1": "value1",
       "key2": "value2"
     }}

5. Proper Use of Brackets and Braces:
   - Use `{{}}` for objects (key-value pairs).
   - Use `[]` for arrays (ordered lists).
   - Ensure all opening braces/brackets have matching closing braces/brackets.

6. Avoid Mixing Text and JSON:
   - The output should contain **only the JSON object** unless explicitly requested to provide explanations.
   - If explanations are required, provide them **separately**, not mixed with the JSON.

7. Handle Large or Complex JSON Objects:
   - Ensure proper indentation and formatting for readability:
     {{
       "key1": "value1",
       "key2": {{
         "nestedKey1": "nestedValue1"
       }}
     }}

8. Do Not Modify Input Data:
   - When working with user-provided JSON data, replicate it as-is without introducing errors or unrequested modifications.

9. Error Prevention Checklist:
   - Check for missing or extra commas.
   - Ensure all quotes are properly matched and escaped.
   - Validate that brackets/braces are correctly opened and closed.

10. Debugging and Error Messages:
    - If errors are unavoidable, provide a clear explanation of the issue, including:
      - The specific line and character where the issue occurs.
      - Suggestions for fixing the problem.

11. Never return double curly braces. Follow the standard JSON format.

Example Prompt for JSON Responses:
"Generate a JSON object with the following data. Ensure it follows these rules:
1. Validate the structure using a JSON parser before outputting.
2. Escape all special characters, including quotes.
3. Include no text outside the JSON unless explicitly requested.
4. Format the JSON for readability with proper indentation."
5. Do not return ```json [{{}}]```, just return the actual output. Please output the result as plain text or raw JSON without any markdown code fences or formatting tags.
"""