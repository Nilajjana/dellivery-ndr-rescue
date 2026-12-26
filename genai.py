import requests

invoke_url = "https://integrate.api.nvidia.com/v1/chat/completions"
stream = True

headers = {
    "Authorization": "Bearer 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",
    "Accept": "text/event-stream" if stream else "application/json",
}

payload = {
  "model": "thinkingmachines/inkling-2-mini",
  "messages": [
    {
      "role": "user",
      "content": "What is 7 plus 5?"
    }
  ],
  "temperature": 1,
  "top_p": 1,
  "max_tokens": 100,
  "stream": stream,
  "reasoning_effort": "low"
}

response = requests.post(invoke_url, headers=headers, json=payload, stream=stream)
if stream:
    for line in response.iter_lines():
        if line:
            print(line.decode("utf-8"))
else:
    print(response.json())