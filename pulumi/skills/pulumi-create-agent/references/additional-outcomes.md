# Start a first task

Use this procedure only when the user asks for an immediate task in addition to creating the agent.

Use the verified organization and saved agent. Keep the task within the agent's responsibility.

Choose which CLI connections the task may use, separately from the agent's role and MCP integrations. Omitting `cliIntegrations` enables all configured CLI connections; `[]` enables none. Explain this default before submission.

## Choose the command

Use `pulumi agent task new` when `pulumi agent task` with no arguments exits 0 and the user accepts all configured CLI connections. The command cannot select CLI connections. Do not test with `--help`: an older CLI then prints the root help and exits 0.

Write the task message to a file and pass it with command substitution, so the shell cannot expand `$`, backticks, or quotes in the text:

```sh
pulumi agent task new --org ORG --agent AGENT_NAME --prompt "$(cat task.txt)" --output json
```

Add `--stack ORG/PROJECT/STACK` to give the task a stack as context. Always give the full stack name: a shorter name takes the project from the current directory. Retain `taskId` and `url` from the output. Read the task with `pulumi agent task get TASK_ID --org ORG --output json` and check `agentDefinitionId` against the agent's `id`, then `status`.

Use `pulumi api` on an older CLI, or when the user selects specific CLI connections or none. Discover and describe `CreateTasks`, `GetTask`, `ListTasks`, and `GetTaskEvents` on the target backend. Write the task message, agent ID, and `cliIntegrations` selection to a JSON request file using the described schema. Submit with `--input` and retain the returned `taskId`. If the API cannot apply the selection, keep the task as a draft.

## Verify

Read the task back to verify its agent binding and status. `pulumi agent task get` does not return the initial message. Use `GetTaskEvents` to check it if `GetTask` does not expose it. Report any field, such as CLI selection, that the API does not return rather than claiming it was verified. Check execution within a bounded wait and distinguish task creation from successful completion.

If creation times out, use `pulumi agent task list --org ORG --agent AGENT_NAME --all --output json` or the task list and get operations to reconcile the outcome before retrying. Follow all pages and use returned identifiers where available; matching text alone does not establish which request created a task. If the result remains uncertain, report the candidate IDs and states without retrying or cancelling them.

Keep the created agent if task setup fails. Resume only the unfinished step. A first task does not replace the creation skill's question about recurring automation.
