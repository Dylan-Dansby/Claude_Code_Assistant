import argparse
import os
import sys
import json
from typing import List
import subprocess

from openai import OpenAI
from openai.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionToolUnionParam,
    ChatCompletionUserMessageParam,
    ChatCompletionFunctionToolParam,
)

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    #0. Define user_message to give to the model
    user_message: ChatCompletionUserMessageParam = {"role": "user", "content": args.p}

    
    #1. Define Messages list starting with the user message
    messages: List[ChatCompletionMessageParam] = [user_message]


    #Define the Read tool
    Read: ChatCompletionFunctionToolParam = {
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

    #Define the Write tool
    Write: ChatCompletionFunctionToolParam = {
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

    #Define the Bash tool
    Bash: ChatCompletionFunctionToolParam = {
        "type": "function",
        "function": {
            "name": "Bash",
            "description": "Execute a shell command",
            "parameters": {
                "type": "object",
                "required": ["command"],
                "properties": {
                    "command": {
                    "type": "string",
                    "description": "The command to execute"
                    }
                }
            }
        }
    }

    #Define tools list
    tools: List[ChatCompletionToolUnionParam] = [Read, Write, Bash]

    #Call the model
    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=messages,
        tools=tools,
    )

    while chat.choices[0].message.tool_calls != None:
        #Call the model
        response = chat.choices[0].message
        messages.append(response)
        for tc in response.tool_calls:
            args = json.loads(tc.function.arguments)
            if tc.function.name == "Bash":
                command = args["command"]
                res = subprocess.run(command,shell=True,capture_output=True,text=True)
                output = res.stdout
                error = res.stderr
                if error == "":
                    result = {
                    "role": "tool",
                        "tool_call_id": f"{tc.id}",
                        "content": output 
                    }
                if output == "":
                    result = {
                        "role": "tool",
                        "tool_call_id": f"{tc.id}",
                        "content": error
                    }
                messages.append(result)

            if tc.function.name == "Write":
                if os.path.exists(args["file_path"]):
                    with open(args["file_path"], "w") as f:
                        write_contents = args["content"]
                        f.write(write_contents)
                else:
                    print("File doesn`t exist. Creating new file at desired location....")
                    with open(args["file_path"], "w") as f:
                        write_contents = args["content"]
                        f.write(write_contents)
                result = {
                    "role": "tool",
                    "tool_call_id": f"{tc.id}",
                    "content": write_contents
                }
                messages.append(result)




            if tc.function.name == "Read":
                with open(args["file_path"]) as f:
                    #Execute Read tool and add it to messages list
                    file_contents = f.read()
                    result = {
                        "role": "tool",
                        "tool_call_id": f"{tc.id}",
                        "content": file_contents
                    }
                    messages.append(result)

        chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=messages,
        tools=tools,
        )




    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")


    if chat.choices[0].message.content:
        print(chat.choices[0].message.content)

    #3. Scan the tool_calls list for the "Read" tool
    for tc in chat.choices[0].message.tool_calls or []:
        #3.5. Parse function args as a json string
        args = json.loads(tc.function.arguments)
        if tc.function.name == "Bash":
                command = args["command"]
                res = subprocess.run(command,shell=True,capture_output=True,text=True)
                output = res.stdout
                error = res.stderr
                if error == "":
                    result = {
                    "role": "tool",
                        "tool_call_id": f"{tc.id}",
                        "content": output 
                    }
                if output == "":
                    result = {
                        "role": "tool",
                        "tool_call_id": f"{tc.id}",
                        "content": error
                    }
        
        if tc.function.name == "Write":
                if os.path.exists(args["file_path"]):
                    with open(args["file_path"], "w") as f:
                        write_contents = args["content"]
                        f.write(write_contents)
                else:
                    print("File doesn`t exist. Creating new file at desired location....")
                    with open(args["file_path"], "w") as f:
                        write_contents = args["content"]
                        f.write(write_contents)
        
        if tc.function.name == "Read":
            with open(args["file_path"]) as f:
                #4. Execute Read tool
                #5. Print Result of Read tool
                print(f.read())


if __name__ == "__main__":
    main()
