```mermaid
flowchart LR
  C[Code change] --> D["cargo spec-lock check-drift"]
  D --> V["cargo spec-lock verify"]
  V --> G[Merge gate]
```
