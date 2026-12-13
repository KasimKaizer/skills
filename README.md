# Skills

## Install a skill

List the available skills with the [skills CLI](https://github.com/vercel-labs/skills):

```sh
npx skills add https://github.com/KasimKaizer/skills --list
```

Replace `<name>` with a skill name from the list:

```sh
npx skills add https://github.com/KasimKaizer/skills --skill <name>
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

The tutor first asks what you already know. You might start by tracing a search
through a maze, then write a program that finds every route to the exit.
The tutor checks your code and asks you to explain your choices.

Teach Me adapts [Jane Street’s Socratic Tutor](https://github.com/janestreet/agent_skills/blob/45a7e47ad18b692e0df94df5619bc38b482f3d51/socratic-tutor/SKILL.md)
and adds hands-on challenges to the tutor’s progress checks.

## License

[MIT](LICENSE.md).
