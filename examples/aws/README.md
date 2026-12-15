# AWS example

Composes all four modules. Defaults are placeholder ids so you can preview without an account:

```bash
infrakit plan examples/aws --var offline_plan=true
```

For a real deployment, supply your own ids (`-var-file`) and AWS credentials, then `infrakit apply examples/aws`.
