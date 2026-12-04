# Design decisions: portfolio, edge platform and control plane

Written on 4 December 2026, before the redesign of `projects.ju25.uk`, `static.ju25.uk` and the
`app.ju25.uk` interface. It records what was studied, what was decided and why.

## What was wrong with the first version

- The projects page was a status table and two diagrams. It said *what* exists but not *why*, and nothing about
  the person who built it.
- `static.ju25.uk` was a correct but plain document. The request trace was the only interactive part.
- `app.ju25.uk/` answered with a JSON object. Visitors met an API, not a product.

## References studied

Read on 4 December 2026. Only references that could actually be opened are listed as studied.

| Reference | Principle taken |
|---|---|
| Vercel design guidelines | Visible focus rings; never rely on colour alone; design empty, loading and error states; skeletons that do not shift layout |
| Linear, "behind the latest design refresh" | Let content lead and dim the chrome; fewer, softer borders; small, consistent navigation |
| linear.app | Dense, scannable lists with status grouping, next to generous whitespace |
| Grafana dashboard best practices | One question per dashboard, general to specific; RED for services, USE for resources; document panels in place |
| Amazon CloudWatch dashboards | Consistent colours per metric; a dashboard doubles as an operational playbook |
| AWS reference architecture diagrams | One-sentence, verb-led summaries; a diagram paired with every case study |
| frankidugboe.com, portfolio-platform | Case-study order: goal, architecture, delivery, security, observability, results, lessons |
| PeaceMaker122/03-Portfolio-Website-Public | Present judgment, not a technology list; drive the page from real project documents |
| Tremor | Tabular numerals; small charts beside key figures; compact tooltips |
| Radix UI, shadcn/ui | Accessible primitives; code you own instead of a locked library |
| GitHub repository best practices | README first, `SECURITY.md`, Dependabot alerts, secret scanning |
| awwwards.com, scrolltide.co, recent.design, sceneai.art, 60fps.design | Showcase structure only: one headline, one primary action, motion that explains rather than decorates |

Not studied: `tim-prater.com/projects` refused the request (HTTP 403). `refero.design` returned no content.
`godly.website` redirected to `recent.design`, which is listed above. The remaining component galleries
(21st.dev, Aceternity, Magic UI, React Bits, Motion Primitives, Dribbble, onepromptdesign, landdding) were not opened.
Their style of glow, glass and gradient effects is something this design avoids on purpose.

## Direction: an engineering field manual

The three sites read like a well-kept operations manual: an editorial layout, monospace annotations, real
identifiers and a small set of status colours that always carry a text label.

- **Paper and ink.** A warm neutral paper (`#f3f1ec`), near-black ink and one signal colour, a burnt orange
  (`#b23a0b`), for the request path and the current selection. There are no purple or blue gradients and no glass.
- **Status is semantic.** Green means verified or healthy, amber means redirected or degraded, red means
  refused or failed. A word always goes with the colour.
- **Console panels for live data.** Live readings sit on a dark panel with monospace figures, so live data
  never looks like explanatory text. Every panel says whether it is *live*, *recorded* (with date and source),
  *explanation* or *simulation*.
- **Rules, not boxes.** Sections are separated by hairlines and numbered mono labels (`02 / Architecture`).
  Cards are used only for things a visitor can choose. Cards are never nested.
- **Motion with a reason.** Only the request path animates, to show direction. Everything respects
  `prefers-reduced-motion`.

## Typography

| Option | Decision |
|---|---|
| Geist, Inter, Space Grotesk, Geist Mono (all SIL Open Font License) | Not used on CloudFront: the content policy is `default-src 'none'` with no `font-src`. Allowing web fonts would be a production infrastructure change made only for appearance, which the brief rules out. |
| System stacks | Used everywhere: `system-ui` and Segoe UI or Roboto for text, `ui-monospace`, SF Mono, Cascadia Mono or JetBrains Mono for identifiers. They load instantly, need no licence and are tuned per platform. |

The character comes from scale, weight and tracking (a tight heavy display size and small, wide-tracked mono
labels), not from a downloaded font.

## Technology choices

| Site | Stack | Why |
|---|---|---|
| `projects.ju25.uk`, `static.ju25.uk` | Hand-written HTML, CSS and plain JavaScript, no build step | The project's own design decision ("no framework or build step") still holds. The pages work fully without JavaScript, the strict CSP needs no changes, and the HTML is validated, accessibility-tested and link-checked in CI. |
| `app.ju25.uk` | React 19, TypeScript and Vite, built in a Node stage of the existing Dockerfile and served by Spring Boot | The interface has state: polling, history and selection. Types and component tests are worth a toolchain there. It builds on the GitHub-hosted runner inside the existing image build, so there is no second hosting platform. |

Libraries left out: Tailwind and shadcn/ui (a few hundred lines of CSS cover this), Motion (CSS transitions are
enough), Recharts (the charts are small SVG sparklines, about 40 lines). Fewer dependencies are fewer things to
patch.

## Honesty rules for data

1. **Live** data is fetched in the browser at view time from a public endpoint. The time it was read is shown.
2. **Recorded** data was copied from a CloudWatch reading, a workflow run or a verification script. It carries its date
   and a link to its source.
3. **Explanation** is static text about how the system is designed.
4. **Simulation** is a click-through of what would happen. It is labelled as such and never calls AWS.

A metric that is not collected is shown as "Not collected", never estimated.

## Routing without infrastructure changes

`projects.ju25.uk` shares the CloudFront distribution and bucket with `static.ju25.uk`. Its viewer-request
function only rewrites `/` and `/projects`. The case studies are therefore plain files such as
`/projects/secure-edge.html`. They work on both hostnames and need no change to the function, the content policy or
Terraform.
