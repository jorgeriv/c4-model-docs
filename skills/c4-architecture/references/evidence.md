# Evidence format

Write an evidence JSON file before modeling current state:

```json
{
  "claims": [
    {
      "statement": "The API container publishes order events to the broker.",
      "sources": ["src/api/events.py", "infra/compose.yml"],
      "confidence": "high"
    }
  ],
  "gaps": [
    {
      "question": "Whether the production worker uses the same broker endpoint is unknown.",
      "searched": ["deploy/", "README.md"]
    }
  ]
}
```

Use `high` only when multiple independent sources agree, `medium` for a direct authoritative source, and `low` for a lead that must not become an asserted architecture fact. Model verified current-state elements only when evidence supports them; retain gaps and low-confidence leads outside the model until verified.
