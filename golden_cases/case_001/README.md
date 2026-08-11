# Golden Test Case #1 — Tryon the rescue dog

**Authentic 2014 Oso mudslide photo reused as a "hero dog" of the 2023 Turkey–Syria earthquake.**

This is SourceTrail's reference case for a **misleading-context** (false-context)
claim: the media is 100% authentic, but the context attached to it is wrong.

## The claim being investigated

> "This rescue dog worked all night and saved 10 lives in the Turkey earthquake."

Circulated on Facebook, X (Twitter) and WhatsApp from February 6, 2023, following
the magnitude-7.8 Turkey–Syria earthquake.

## The truth

| | Original | Current claim |
|---|---|---|
| **Media** | Reuters photograph of rescue dog **Tryon** | Same photograph |
| **Date** | March 30, 2014 | February 6, 2023 |
| **Location** | Oso, Washington, USA | Turkey / Syria |
| **Event** | Oso (SR 530) mudslide | Turkey–Syria earthquake |
| **Caption** | Waiting at the decontamination area after searching | "Saved 10 lives" |

## Why this is a golden case

It satisfies all five criteria:

1. **Authentic original media** — a real Reuters news photograph, not a fabrication.
2. **Earlier publication established** — Reuters Pictures archive, dated March 30, 2014.
3. **Same media later reused** — identical image circulated in Feb 2023.
4. **Context changed** — date, location, event *and* caption all changed.
5. **Multiple reliable sources** — five independent organizations documented the reuse.

## Independent verification sources

| Source | Date | What it establishes |
|---|---|---|
| [Reuters Fact Check](https://www.reuters.com/article/fact-check/images-of-two-rescue-dogs-pre-date-2023-turkey-syria-earthquakes-idUSL1N34T10A/) | 2023-02-13 | Reverse-image search → photo captured March 2014, Oso mudslide |
| [AP Fact Check](https://apnews.com/article/fact-check-rescue-dog-turkey-earthquake-615894175881) | 2023-02-09 | 2014 photo by a Reuters photographer near Oso, Washington |
| [AFP Fact Check](https://factcheck.afp.com/doc.afp.com.338W4BA) | 2023-02-09 | Old US image, not from the 2023 quake |
| [Lead Stories](https://leadstories.com/hoax-alert/2023/02/fact-check-this-picture-of-dog-rescuing-people-does-not-show-turkey-after-february-6-2023-earthquake.html) | 2023-02-08 | Quotes the original Reuters caption naming "Tryon" |
| [NewsMobile](https://www.newsmobile.in/nm-fact-checker/fact-check-post-of-a-rescue-dog-from-2014-washington-landslide-falsely-linked-to-turkey-earthquake/) | 2023-02-14 | Reverse-image match to Reuters, March 30, 2014 |

Original archive: [Reuters Pictures — GM1EA3V0CJ301](https://pictures.reuters.com/archive/USA-MUDSLIDE-WASHINGTONSTATE-GM1EA3V0CJ301.html)

## Files

```
case_001/
├── case.json            # machine-readable ground truth (engine contract)
├── original/
│   └── metadata.json    # provenance of the original photograph
├── current/
│   └── claim.json       # the viral claim under investigation
└── README.md
```

## How the engine is tested against it

| Phase | Test |
|---|---|
| A Input | Submit image URL or claim text |
| B Claim extraction | Extract entity "rescue dog", location "Turkey", date 2023-02-06 |
| C Source discovery | Reverse-image search must surface the 2014 Reuters origin |
| D TRACE | Reconstruct: Reuters photo (2014) → reposts → viral 2023 post |
| E CONTEXT | Detect changes to date / location / event / caption |
| F VERIFY | Find primary (Reuters, AP) + supporting (AFP, Lead Stories, NewsMobile) evidence |
| G RESULT | Reach **Misleading Context** with an evidence-backed explanation |
