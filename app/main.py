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
    
    messages=[{"role": "user", "content": args.p}]
    
    def error():
        messages.append({"role": "tool", 
                    "tool_call_id": tool_call.id, 
                    "content": "Error"
        })
        
    def append_msg(id, content):
        messages.append({"role": "tool", 
                    "tool_call_id": id, 
                    "content": content
        })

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
            },
            {
                "type": "function",
                "function": {
                    "name": "Write",
                    "description": "Write content to a file",
                    "parameters": {
                    "type": "object",
                    "required": ["file_path", "content"],
                    "properties": {
                        "file_path": {
                        "type": "string",
                        "description": "The path of the file to write to"
                        },
                        "content": {
                        "type": "string",
                        "description": "The content to write to the file"
                        }
                    }
                    }
                }
                }  
            ],
        )
        
        messages.append(chat.choices[0].message)
        
        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

        if chat.choices[0].message.tool_calls and len(chat.choices[0].message.tool_calls) > 0:
            for tool_call in chat.choices[0].message.tool_calls:
                tool_name = tool_call.function.name
                tool_param = json.loads(tool_call.function.arguments)
                id = tool_call.id
                try:
                    file_path = Path(tool_param.get("file_path"))
                
                    if tool_name == "Write":
                        content = tool_param.get("content")
                        file_path.parent.mkdir(parents=True, exist_ok=True)
                        file_path.write_text(content)
                        
                        append_msg(id, "Success")
                    
                    elif tool_name == "Read":
                        append_msg(id, Path(tool_param.get("file_path")).read_text())
                        
                except:
                    append_msg(id, "Error")
            
        else: 
            print(chat.choices[0].message.content)
            break

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)


if __name__ == "__main__":
    main()
