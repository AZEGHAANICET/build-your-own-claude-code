import argparse
import os
import sys
import json
from sys import stdout

from openai import OpenAI
import subprocess

API_KEY = os.getenv("OPENROUTER_API_KEY", default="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")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    messages=[{"role": "user", "content": args.p}]
    while True:
        chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=messages,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "The path to the file to read",
                            }
                        },
                        "required": ["file_path"],
                    },
                },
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
            },
            {
                "type": "function",
                "function":{
                    "name": "Bash",
                    "description":"Execute a shell command",
                    "parameters":{
                        "type":"object",
                        "required":["command"],
                        "properties":{
                            "command":{
                                "type":"string",
                                "description":"The command to execute"
                            }
                        }
                    }
                }
            }
        ]
    )

        response = chat.choices[0].message
        message_dict = {
            "role": response.role,
            "content": response.content,
        }

        if hasattr(response, "tool_calls") and response.tool_calls:
            message_dict["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in response.tool_calls
            ]
            messages.append(message_dict)
            if not message_dict.get("tool_calls"):
                print(response.content)
                break
            for tc in response.tool_calls:
                args_dict = json.loads(tc.function.arguments)
                if tc.function.name =="Read":
                    if tc.function.name == "Read":
                        with open(args_dict["file_path"]) as f:
                            result = f.read()
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tc.id,
                                "content": result,
                            }
                        )
                if tc.function.name == "Write":
                    with open(args_dict["file_path"], "w") as f:
                        f.write(args_dict["content"])
                    messages.append({
                        "role":"tool",
                        "tool_call_id": tc.id,
                        "content": args_dict["content"]
                    })
                if tc.function.name == "Bash":
                    command = args_dict["command"]
                    result = subprocess.run(command, shell=True, capture_output=True, text=True)
                    if not result.stderr:
                        print(result.stdout)
                    print(result.stderr)
                    messages.append({
                        "role":"tool",
                        "tool_call_id":tc.id,
                        "content": result.stdout if not result.stderr else result.stderr
                    })

        else:
            print(response.content)
            break




if __name__ == "__main__":
    main()
