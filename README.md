# openaeo

A free Claude skill that shows you why AI recommends your competitors instead of you, then gives you the pages to build and the emails to send.

By Jeet Bhanushali ([@iojeet](https://instagram.com/iojeet)), [iojeet.com](https://iojeet.com). No API keys and no paid tools beyond your own Claude plan.

## What it does

1. Writes 20 questions your buyers ask AI, without naming you.
2. Asks Claude each one from an empty session that does not know who you are.
3. Counts which brands Claude recommends.
4. Opens every page Claude cited and lists the ones that name a competitor and not you.
5. Checks that AI crawlers can read your site, and what AI gets wrong about you.
6. Gives you a short report: pages to build, pages to get onto, facts to fix, and the 3 things to do first.

## Install (Claude Code)

```
/plugin marketplace add iamjeeth/openaeo
/plugin install openaeo@iojeet
```

Then say:

```
Run openaeo on https://yoursite.com
```

You need Claude Code logged in to a paid Claude plan, and Python 3.9 or newer. One audit is 20 short Claude runs with web search, and they count towards your plan's usage.

## The skills inside

| Skill | Use it when |
|---|---|
| `openaeo` | You want to know who AI recommends instead of you, and what to do about it. Start here |
| `saas-pages` | You want the full list of pages your site needs |
| `chatgpt-sources-outreach` | You want to email the people who write the pages AI cites |
| `launch-seo` | Your site is new and Google does not show it yet |

`openaeo` hands work to the others, and each one also works alone.

## A real run

I ran it on my own site, iojeet.com, on 25 Dec 2026. Claude recommended me in 0 of 20 answers. The top agency got 9. Asked about me by name, Claude knew my services and my price. It just never brought me up.

It cited 158 pages. At least 74 were on the site of a brand it recommended, mostly their own "best agency" lists.

## What it does not do

- It asks Claude automatically. For ChatGPT, Gemini and Perplexity it gives you the questions to paste in yourself.
- One run is a snapshot of one day. AI answers change from run to run.
- A cited page is a page the AI read. That does not prove the page caused the recommendation.
- It does not promise you a ranking, and it sends nothing without asking you.

## Disclosure

`launch-seo` includes optional steps that use scorebadge.com, a tool I built. It asks you first, and you can skip them.

## License

MIT
