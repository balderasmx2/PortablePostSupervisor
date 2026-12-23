# Summit · one local handoff

An editor needs to replace a sign and prepare two original plates with eight frames before and after each cut. Is the request feasible?

1. On Linux install the prerequisites in README.md. Run bash setup.sh once, then bash shot-demo.sh. Each launch makes a fresh synthetic case. Use a project path without spaces.
2. In Perplexity choose Local and disable cloud fallback, web and connectors. Drag **Drag full demo to Perplexity** into a new conversation and press Send. Only task text, parameters, local tool path and case ID travel. Review local permissions. Leave Firefox open.
3. The agent chooses its tools, evaluates the insert, checks changes and considers turnover. The edit pulls the original source plates. The preview is separate. The agent may defer turnover.
4. Open the comparison, toggle Difference and Wipe, and check the advice. The rectangle is an allowance. Inspect the content inside too. The 48-frame fixture is 960 × 540 at 24 fps. The first cut has two head frames and the second has three tail frames available.
5. Retain runs/CASE/events.jsonl privately. CLI calls alone do not authenticate the model. Use ./go shots CASE to reopen. Regression tests use .venv-local/bin/python -EsB -m unittest discover -v.

The layers ZIP includes import-shot.jsx for testing in After Effects. Extract it, inspect the script and select the exact source and result. The optional mask sequence is a disabled guide. This builds a review stack. It does not reconstruct effect nodes or save a project. Syntax checked only.

## Rehearsal results

In the local Portable Computer rehearsal the agent rendered the approved insert, checked both cuts and deferred turnover. With eight requested handles per side, shots 1 and 2 lacked six head and five tail frames respectively. The first cut uses F2 through F19 and the second uses F24 through F44. Endpoints in the CSV are exclusive.

The agent misstated the rectangle height and maximum count. A follow-up verified every rendered matte against the rectangle. The largest connected outside change was four pixels versus a reporting threshold of 52. This is why the UI separates measured facts from the written advice. The operator decides whether to accept shorter handles.

## Executive overview

Run `./go demo` and then `./go overview CASE_ID` using the printed ID. For an existing desk, click Overview. Drop the task into Perplexity Local with network tools disabled. Keep the panel open as the agent chooses checks, considers a separate candidate and records a recommendation. The task covers the entire case regardless of the version picker. Prepared speech is evidence from registration. The editor decides whether a detected hold was intentional.

Select a version and use View F… for estimated proxy positions. Check native footage before deciding. Save report creates a static local HTML snapshot with event history. Print / PDF omits the log. Both can contain private material. Audit ZIP is for internal use. Keep the original case and its event log. The Summit tour shows a fresh handoff followed by a previous recorded case. It does not represent a new model run.

## Offline Summit comparison

After reproducing the recorded Summit scenario with Perplexity Local, use the case ID from the dashboard in place of CASE_ID.

    .venv-local/bin/python -EsB tools/replay.py runs/CASE_ID runs/CASE_ID/Summit.html

Open the resulting file in a browser. The script requires FFmpeg and a synthetic Summit case matching the demonstration metrics, with the reference V02 and repaired C01. It checks the three files against the recorded hashes. Use a new output filename for another export. The replay includes 25 cropped frames per version and a compressed listening copy, so keep it local. The narration on the page describes the original rehearsal. This is a fixed educational example. It does not run inference or authenticate which agent made a decision. For other cases use the dashboard's Save HTML action.
