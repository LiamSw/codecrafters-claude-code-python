import argparse
import os
import sys
import json
from pathlib import Path

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    
    messages=[{"role": "user", "content": args.p}],

    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=[{
                "type": "function",
                "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file",
                    "parameters": {
                    "type": "object",
                    "properties": {
                        "file_path": {
                        "type": "string",
                        "description": "The path to the file to read"
                        }
                    },
                    "required": ["file_path"]
                    }
                }
            }],
        )
        
        messages.append(chat.choices[0].message)
        
        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        if chat.choices[0].message.tool_calls and len(chat.choices[0].message.tool_calls) > 0:
            for tool_call in chat.choices[0].message.tool_calls:
                tool_name = tool_call.function.name
                tool_param = json.loads(tool_call.function.arguments)
                
                try:
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": Path(tool_param.get("file_path")).read_text()
                    })
                except:
                    messages.append("Error with the tool\n")
            
            # if tool_name == "Read":
            #     if "file_path" not in tool_param: print(chat.choices[0].message.content)
            #     else: print(Path(tool_param.get("file_path")).read_text())
                
        else: 
            print(chat.choices[0].message.content)
            break

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)


if __name__ == "__main__":
    main()
