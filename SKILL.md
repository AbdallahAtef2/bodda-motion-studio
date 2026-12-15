---
name: bodda-motion-studio
description: Render and check Bodda’s 16:9 documentaries and 9:16 Arabic shorts from local voice, stills, clips and SRT. Use for DepthFlow shots, Remotion SQL or vocabulary animations, FFmpeg assembly, review cuts and QC for Clear Stack, Mastery Journey and أبعاد مجهولة.
---

# Bodda Motion Studio 0.5

Read [دليل التشغيل](references/start-ar.md) for commands relative to this folder. Use a writable copy of the templates in the job workspace. Choose new output paths and preserve source files. Keep the work private and return a review copy. Do not publish or delete inputs.

1. Run `python scripts/bodda_motion.py check`. Verify actual renders before reporting a renderer. Confirm the requested aspect ratio and channel. Read supplied brand references and time the voice with ffprobe. Write a scene list with cue, start/end, file, movement, visual purpose and alternative. Preserve pauses and use no music by default.
2. Use `scripts/bodda_motion.py shot` for clips or simple stills. Choose fit for essential edges, diagrams and text. For fill, supply manual focal coordinates after inspecting the frame. For clips omit camera flags. Examine motion and audio after rendering.
3. For documentary photos use `scripts/depth.py` with a registered map (white near) and matched framing. Try two seconds first. Reduce strength if edges stretch. Inspect transitions, faces, horizon and thin details. Use --strict when depth is required. Identify fallback renders as 2D. Use offline weights by default. Do not request model downloads without authorization.
4. For Clear Stack, adapt CountDemo in assets/remotion. Keep code left-to-right, Arabic right-to-left, show choices before timed reveals, and test counts including NULL. For Mastery Journey, adapt WordFocus. Time each reveal to speech and move the term to the list after pronunciation. The examples cover three rows or terms. Extend the component, timing and layout for longer episodes. Do not reuse sample content as final narration. If Remotion is unavailable the Python demo is a fixed SQL example only.
5. Prepare each shot in its final orientation. Fill a copy of assets/plan.json and run scripts/assemble.py to join shots with the approved narration and optional timed SRT. Keep original clip audio unless explicitly authorized to replace it. If a dialogue mix is needed, create that approved mix separately. Never trim voice to hide a duration error.
6. Check the .qc.json and .sheet.jpg, inspect every cut and listen to the full mix. Check Arabic shaping, reading speed, wrong text, UI overlap, clipped edges, bars, flash frames, synchronization and silence. Repair and recheck. Report exact tools and fallback use. Deliver the MP4, plan, sheet and limitations for review.

The three silent clips in assets/examples are visual references. Inputs, models, FFmpeg, fonts and npm packages are provided by the runtime or installed separately. No account access is required to run local tasks.
