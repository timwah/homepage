# What fonts do AI leaders' sites use, and what looks AI-generated? (checked 2026-12-22)

One question from [product references](../product-references.md). Tags:
**[src]** official docs, code or spec, **[seen]** observed first-hand,
**[blog]** third party, unverified, **[vendor]** the company's own marketing.

Asked: which typefaces do AI thought leaders and labs really use, is monospace
common, and does Instrument Sans avoid the "AI-generated" look? Monospace body
text is close to absent, and it is one of the things Claude reaches for.

## What the sites use

Method: opened each home page in Chrome (light preference, 1300 px wide) and
read the font the browser rendered for the largest text and for the most
common text. A hand-picked sample, not a survey of the field.

- **28 personal sites:** monospace body text on none. Body text is sans on 19
  and serif on 9; about half set their name or main heading in a serif. 13 use
  a font already on the reader's device for body text. All had a light
  background. **[seen]** Examples:
  - Serif: [Dario Amodei](https://darioamodei.com) (Anthropic Serif),
    [Chip Huyen](https://huyenchip.com) (Lora),
    [Gwern](https://gwern.net) (Source Serif 4),
    [Jason Wei](https://www.jasonwei.net) (Adobe Garamond),
    [Chris Olah](https://colah.github.io) (CMU Serif)
  - Sans: [Andrej Karpathy](https://karpathy.ai) (Helvetica),
    [Eugene Yan](https://eugeneyan.com) (Atkinson Hyperlegible Next),
    [Hamel Husain](https://hamel.dev) (Source Sans Pro),
    [Guillermo Rauch](https://rauchg.com) (Geist),
    [Andrew Ng](https://www.andrewng.org) (ABC Diatype)
  - Serif name over sans text: [Shreya Shankar](https://www.sh-reya.com),
    [Sam Altman](https://blog.samaltman.com),
    [Simon Willison](https://simonwillison.net),
    [Maggie Appleton](https://maggieappleton.com), [swyx](https://www.swyx.io)
  - Also read: vickiboykis.com, thesephist.com, nat.org, lethain.com,
    patrickcollison.com, leerob.com, oneusefulthing.org, jeremy.fast.ai,
    sebastianraschka.com, paulgraham.com, interconnects.ai, jxnl.co,
    lilianweng.github.io
- **12 companies:** monospace body text on one,
  [Safe Superintelligence](https://ssi.inc). Most of the rest use a typeface of
  their own: Anthropic, Mistral, Cursor, Perplexity, Cohere, Google DeepMind.
  Where monospace appears, it is 1% to 10% of the text. **[seen]**

## What reads as AI-generated

- **Anthropic's frontend-design skill** lists current tells. Several are on
  this site: "a tracked-out ALL-CAPS eyebrow label above every heading", meta
  strings joined with middle dots, "WORD — fragment" labels with a spaced em
  dash, and tinted near-black standing in for black. **[src]**
  [SKILL.md](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)
  (read 2026-12-22)
- **Anthropic's write-up on the skill** gives Claude a list of suggested
  fonts; its "code aesthetic" is "JetBrains Mono, Fira Code, Space Grotesk".
  It also bans Inter, Roboto, Open Sans, Lato and system fonts. **[src]**
  [Improving frontend design through Skills](https://claude.com/blog/improving-frontend-design-through-skills)
  (2025-11-12; read 2026-12-22)
- **Violet and indigo accents** are the most cited tell of all, traced to
  Tailwind UI's old indigo buttons. **[blog]**
  [925Studios](https://www.925studios.co/blog/ai-slop-design-tells),
  [DEV](https://dev.to/alanwest/why-every-ai-built-website-looks-the-same-blame-tailwinds-indigo-500-3h2p)
  (2026-03-25),
  [Khalid Builds](https://khalidbuilds.com/guides/deslop-ai-website)
  (2026-11-30). The last
  one says it is the pile-up that gives a site away: "Five or more together".
- **Swapping to the next popular font repeats the problem.** DIXI warns
  against Instrument Serif and Space Grotesk as fixes. **[blog]**
  [DIXI](https://www.dixi.agency/blog/why-ai-websites-look-the-same) (2026-11-17)

## Trends

- **Serifs are the AI-brand look,** to seem more human and to differ from a
  decade of sans, says a Monotype creative director. **[blog]**
  [Creative Bloq](https://www.creativebloq.com/design/fonts-typography/why-ai-brands-are-obsessed-with-serif-fonts)
  (2026-05-06)
- **Instrument Serif is already worn out:** "the default font that AI itself
  started using". **[blog]**
  [Keya Vadgama](https://keyavadgama.substack.com/p/thoughts-on-brand-typography) (2026-10-10),
  and [Creative Bloq](https://www.creativebloq.com/design/fonts-typography/serif-fonts-are-back-in-fashion-and-i-couldnt-be-happier)
  (2025-11-18)
  reports designers calling it lazy.
- **Instrument Sans** is a different typeface from the same studio. None of the
  nine articles read names it as a tell. That is absence of evidence only: it
  is popular, and the names are easy to confuse.

- **What designers say they will use in 2027:** Söhne (paid) is the most
  mentioned, then Atkinson Hyperlegible Next (free). Themes: type that feels
  made by a person, reworked classics, and "serifs with personality". Neutral
  workhorse grotesks "have largely slipped off the radar". A reader poll, so a
  mood, not usage data. **[blog]**
  [Creative Boom](https://www.creativeboom.com/inspiration/top-50-fonts-in-2027/)
- **What shipped in 2026:** a review of about sixty Fonts In Use staff picks
  puts the expressive serif first and remixed revivals second. **[vendor]**
  [Blaze Type](https://blazetype.eu/blog/type-trends-2027) (2026-11-14), a
  foundry that sells such fonts.

Articles were read 2026-12-22.

**Couldn't read:** openai.com and x.ai (403), joschu.net and yann.lecun.com
(did not load).

**Decided 2026-12-22:** Atkinson Hyperlegible Next for the whole page, chosen by
Tim from fourteen looks on the real page; 16.2 KB of fonts. The
recommendation before that was:

**For timrobles.xyz:** set the header and the body in Instrument Sans, and drop
JetBrains Mono. Changing only the header leaves the strongest tell in place. It
fits the 20 KB font limit in `check.py` if trimmed: about 15.2 KB for regular
and medium with basic Latin, plus 2.6 KB for an italic holding only the letters
used (measured, not yet built). The font is not the whole look: the violet
accent, all-caps labels, " — " and " · " remain, and are Tim's call.
