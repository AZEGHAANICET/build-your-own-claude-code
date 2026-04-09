#!/usr/bin/env python3

import argparse
import os
import sys
import json
from openai import OpenAI
from dotenv import load_dotenv

# Charger .env si présent
load_dotenv()

API_KEY = os.getenv(
    "OPENROUTER_API_KEY",
    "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"
)
BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", required=True)
    args = parser.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    # Choisir le modèle local ou cloud
    is_local = os.getenv("local", "false").lower() == "true"
    model = "z-ai/glm-4.5-air:free" if is_local else "anthropic/claude-haiku-4.5"

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    messages = [{"role": "user", "content": args.p}]

    while True:
        chat = client.chat.completions.create(
            model=model,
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
                }
            ],
        )

        response = chat.choices[0].message
        if not response:
            break

        # ⚡ Print la réponse principale pour CodeCrafters
        if response.content:
            print(response.content.strip())

        # Gestion des tool calls
        if hasattr(response, "tool_calls") and response.tool_calls:
            for tc in response.tool_calls:
                if tc.function.name == "Read":
                    args_dict = json.loads(tc.function.arguments)
                    file_path = args_dict.get("file_path")
                    if file_path and os.path.exists(file_path):
                        with open(file_path, "r") as f:
                            result = f.read()
                        # Ajouter la réponse du tool pour continuer la conversation
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": result
                        })
            # Ajouter un message vide d’assistant pour continuer la boucle
            messages.append({"role": "assistant", "content": ""})
        else:
            # Pas de tool_calls → fin de boucle
            break

if __name__ == "__main__":
    main()