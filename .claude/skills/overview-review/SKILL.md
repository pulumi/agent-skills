---
name: overview-review
description: Review whether the pulumi-overview skill still tells the right Pulumi story after a change to another skill in this repository. Use when a pull request or branch in pulumi/agent-skills adds, updates, renames, or removes a skill other than pulumi-overview, before opening the PR or when asked to review it. Do not use for work outside the pulumi/agent-skills repository.
---

# Overview review

`pulumi/skills/pulumi-overview/SKILL.md` ("the overview") is the first skill an agent loads for infrastructure work. It explains how the parts of Pulumi fit together, and its table "Routing to specialized skills" ("the routing table") sends the agent to the other skills. An agent that starts there learns about a capability only from what the overview says about it. Your job is to check that the overview still says enough after this change, and to give the exact edit when it does not.

## What to read

This skill runs in two ways, and they differ in how you get the three items below.

- **In CI:** `scripts/review_overview.py` puts all three items in the message you receive, and you cannot run commands. Review what the message contains.
- **In a coding session:** nothing is given to you. Run `git merge-base origin/main HEAD`, then `git show <merge-base>:pulumi/skills/pulumi-overview/SKILL.md` and `git diff <merge-base> HEAD -- '*/skills/*'`.

1. The overview as it was before this change. Do not start from the version that already contains the change, or you judge the change against itself. Work out what the overview explains: which parts of Pulumi it names, how it relates them, and which topics it covers itself and which it leaves to another skill.
2. Each changed skill: the diff, and the `SKILL.md` after the change. A change to any other file in the skill's directory, such as a file under `references/`, counts as an update to that skill. Read `use_cases.yaml` when you have it; it lists the user requests the skill should handle.
3. The change to the overview, if there is one.

## Which skills the overview can describe

A skill's path starts with its plugin group. For example, `migration/skills/pulumi-cdk-to-pulumi` is in the `migration` group. The group decides what the overview can say about the skill.

- `pulumi/`: installed together with the overview. The paragraph after the routing table lists these skills as always available.
- `migration/` and `delegation/`: installed separately. The overview can send an agent to them, but the paragraph after the routing table must name the plugin that contains them and say that they may be absent.
- `package-maintenance/`: for people who maintain provider repositories, not for people who manage infrastructure. The overview does not cover that work. Give these skills the result "no change needed" unless the change makes a statement in the overview false, and do not write a gap note for them.

## Decide where the change fits

For each added or updated skill, answer these questions in order.

1. **Does the overview already say enough about this skill?** Read the row for the skill in the routing table and every sentence that names it. For a new skill, the answer is no; go to question 2. For an updated skill, ask whether those words are still true and still tell an agent when to use the skill. A fix, more detail, or a new way to do the same task leaves them true. In that case skip questions 2 and 3, and answer question 4.

   One special case: the update adds nothing new, and the overview did not name the skill before the change. That omission is older than this change. Write "not in the overview before this change" in the skill's bullet in your output, and give the skill the result "no change needed".
2. **How does the new capability relate to what the overview already explains?** Answer with a fact about Pulumi, not with a location in the document. Good: "Delivery orders the updates of many stacks, and Deployments runs one operation on one stack." Not enough: "This belongs in the Pulumi Cloud section." Then name the section an agent would be reading when the capability becomes relevant, if there is one.
3. **Would an agent that has read only the overview use this capability at the right moment?** Take a request the skill should handle and follow the overview as an agent would. If the overview tells the agent to run a different command for that request, a row in the routing table does not fix the problem; the text that gives that instruction needs the edit. A row in the routing table is enough when no instruction in the overview leads the agent elsewhere for that request.
4. **After this change, is anything in the overview false, or does the overview contain step-by-step instructions that are now in the skill?** Check commands, defaults, safety rules, and the list of skills in the paragraph after the routing table.
   - If the overview and the skill disagree, quote both texts and write the overview edit that matches the skill. Say that you assumed the skill is correct, because you cannot test the command.
   - Two kinds of overlap are intended, so do not report them: a short summary of what the skill covers, and a rule that prevents a failure the skill diagnoses.
   - Report only problems this change causes. If the overview omitted a skill before this change, do not report that. Exception: if this change makes the overview name the skill for the first time, the change must also add the skill's row in the routing table and its entry in the list after the table.

For a removed skill, find each place the overview named it before the change: sentences, the routing table, and the list after the table. Each mention that remains after the change sends an agent to a skill that does not exist, so each one needs an edit. Treat a rename as a removal of the old name plus an update under the new name.

There is no fixed rule for how much the overview should say. The overview tells an agent which direction to take, and the specialized skill tells it how to do the work. Recommend the smallest edit that lets an agent find and correctly choose the capability. The overview stays short so that agents read all of it.

## Then review the overview change

**If the change edits the overview:** compare the edit with your answers above. Report each point where the edit describes the capability's relation to the rest of Pulumi differently from your answer to question 2, omits something from your answers, names a command, skill, or plugin that does not match the skill, or copies the skill's step-by-step instructions. If part of the edit is about something other than the changed skills, write "not checked" for that part.

**If the change does not edit the overview:** decide whether it should have. If it should, write the edit.

**If the overview has no section about the part of Pulumi that the skill covers:** for example, a skill about Pulumi Agents when the overview does not mention Pulumi Agents. Do not put the capability in the nearest section. Recommend a row in the routing table so that agents can find the skill now. Then decide whether to add a gap note: at most two sentences that say what the overview would have to explain, so that a maintainer can decide. Add the note only when an agent cannot choose the capability correctly without that explanation. When the user's request already names the task, the row is sufficient and you write no gap note.

## Output

Write the review in Markdown, in this shape. The template is indented only to set it apart here; do not indent your review.

    ### Overview skill review

    **Overview skill:** <"No change needed" | "Updated correctly" | "Updated, with problems" | "Needs an update">

    - **<skill name>** (<no change needed | updated correctly | updated, with problems | needs an update>): <one sentence: what the change adds and how it relates to what the overview explains>

    **Gap in the overview:** <at most two sentences>

    **Edits:**
    1. <skill name>, <section of the overview>: <the phrase to change and its replacement, or the text to add or remove>

- Write one bullet for each changed skill. The verdict on the "Overview skill" line is the most severe result among the bullets, in this order: needs an update, updated with problems, updated correctly, no change needed.
- Leave out the "Gap in the overview" line and the "Edits" list when you have nothing to put there. Do not write "None".
- When every skill has the result "no change needed", write only the heading, the verdict line, and the bullets. Keep each bullet under 15 words.
- Keep the review under 200 words, not counting text inside edits.
- In an edit, quote only the phrase that changes. Quote it from the overview as it is after this change, so that the author can find it in their branch. For the list after the routing table, write: add `<name>` to the list of skills in the `pulumi` plugin.
- Do not restate the diff, and do not comment on the quality of the skill itself; another check covers that.
