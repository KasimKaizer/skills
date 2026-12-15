# Skills

## Install a skill

List the available skills with the [skills CLI](https://github.com/vercel-labs/skills):

```sh
npx skills add https://github.com/KasimKaizer/skills --list
```

Replace `<name>` with a skill name from the list:

```sh
npx skills add https://github.com/KasimKaizer/skills --skill <name> -g
```

Or paste this prompt into your agent.

```text
Install one skill from https://github.com/KasimKaizer/skills into this agent for every project.

Run `npx skills add https://github.com/KasimKaizer/skills --list`. Show each name and description. Ask which skill to install, then wait.

When I name one, run `npx skills add https://github.com/KasimKaizer/skills --skill <name> -g -y -a <agent-id>`. Use this agent's id. If you cannot tell the id, omit `-a`. When the install finishes, report success with the skill name and the installed path. If a command fails, report the error.
```

If your agent supports `SKILL.md`, you can also just copy the entire skill
directory into your agent’s skills folder.

## Teach Me

[Teach Me](teach-me/SKILL.md) uses the [Socratic method](https://en.wikipedia.org/wiki/Socratic_method)
to teach you a topic one question at a time.

To start a lesson, invoke `teach-me` with a topic. For example:

```text
/teach-me backtracking in Python
```

The tutor asks what you already know before it teaches. It also shows a map of your
level on each part of the topic. You choose where to start.

Teach Me adapts [Jane Street’s Socratic Tutor](https://github.com/janestreet/agent_skills/blob/45a7e47ad18b692e0df94df5619bc38b482f3d51/socratic-tutor/SKILL.md)

## License

[MIT](LICENSE.md)
