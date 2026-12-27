import anthropic
c = anthropic.Anthropic()
r = c.messages.create(model="claude-haiku-5-5", max_tokens=50,
    messages=[{"role": "user", "content": "Reply with only a eight-word greeting. No other text."}])
print(r.content[0].text, r.usage)