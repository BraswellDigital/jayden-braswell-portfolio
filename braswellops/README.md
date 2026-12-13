# BraswellOps: a shared memory and handoff system for AI agents

I work with four AI agents: ChatGPT, Codex, Claude Code and Claude Desktop. Each one is strong on its own, but none of them remembers what the others did, and two models agreeing with each other is not the same as a fact being true. BraswellOps fixes both problems. It is a private Obsidian vault, stored as plain Markdown and version-controlled on a private GitHub repository, that every agent reads before it starts and writes to when it finishes.

The vault itself stays private. This page describes how it works.

## How it works

- **One source of truth.** Markdown files in Obsidian, tracked in Git. Any agent with repository access sees the same state.
- **Read before you work.** Every agent reads `START_HERE.md` and the relevant project status note before touching anything.
- **Dated handoffs.** After substantive work, the agent writes a short handoff in its own dated file (for example `2026-12-12-codex-atlas-alpha-01.md`), so two agents never edit the same file at once.
- **Evidence labels.** Every record separates five things: user-confirmed facts, independently verified facts, agent inferences, recommendations and unresolved questions.
- **History is kept.** Old decisions are marked superseded, never silently overwritten. Disagreements between agents are recorded, not smoothed over.
- **Cross-agent review.** One agent's work is checked by another before I act on it.

## A real example

The first live loop ran on my Atlas project in December 2026. Codex wrote a status note and handoff from Atlas's own records. I checked it against the originals. A Claude session reviewed it with read-only access to the Atlas repository and found that a run I thought was slow because of a market-data fetch was actually my laptop going to sleep, proven from the system power log. That changed the next action from "fix the code" to "nothing in the code is broken." The Atlas repository was never modified during the review.

## Safety

- Git exclusions use file names and paths to keep sensitive files out, and are paired with manual review of note contents before committing.
- Dec 10, 2026 foundation checks covered 131 internal links and 56 Git exclusions.
- Agents that review a project get read-only access to its repository.
- No paid infrastructure and no background services run on their own.

## Galaxy view

A small local app (Vite + Three.js) reads the vault's links and renders every note as a star and every link as a connection, grouped by folder. Clicking a star opens that note in Obsidian. It runs only on my machine, because note titles can be private.

## Status

Foundation built and verified, access tested for ChatGPT and Claude, and the first real handoff and review completed on Atlas. Templates and the Career/JobPilot and Braswell Digital status notes are complete.
