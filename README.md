# hand-off-auto

A fitter who has turned the selector to Off and put a hand in the pump must not be overruled by a start sent from a screen. So the motor starter itself obeys its panel selector. In Off every remote start is refused and the motor stops. In Hand it runs and a remote stop is refused: the panel has it. In Auto it follows remote commands. The selector passes through Off between Hand and Auto, so turning it to Auto never starts the motor by itself, whatever was asked earlier. The screen subscribes to `waterworks://booster/3` and shows the starter's own answers, with a count of reports with the motor running and the selector in Off, which stays at 0.

| What happens | The starter |
|---|---|
| Remote start, selector in Off | refused: the selector is OFF at the panel |
| Selector to Auto | selector AUTO · motor stopped until a remote start |
| Remote start | remote start · motor running |
| Selector to Off | selector OFF · motor stopped · remote starts are refused |
| Selector back to Auto | selector AUTO · motor stopped until a remote start |
| Selector to Hand | selector HAND · motor running from the panel |
| Remote stop, selector in Hand | refused: the selector is in HAND · stop it at the panel |

## What is here

- `hoac/hoac.c` — a C stand-in for the motor starter, its motor and the selector on its panel. There is no hardware; the selector buttons stand in for a hand on the panel and are labelled so.
- `starter_server/` — Dart MCP server (`mcp_server` from pub.dev) that runs the starter, keeps its reports and log as the resource `waterworks://booster/3`, and serves the app's page as a `ui://` resource.
- `hand_off_auto.mbd/` — the app as a folder of JSON. No build step.
- `captures/` — screenshots taken from AppPlayer by `verify.py`.
- `verify.py`, `verify.sh` — the check.

## Open it in AppPlayer

Build the stand-in once with `cc -O2 -o hoac hoac.c` in `hoac/`. Add a server app with command `dart`, arguments `run <absolute path>/starter_server/bin/server.dart`. The server finds its own files from where it is, so no working folder is needed.

## Verify

```bash
bash verify.sh
```

Over MCP first, every row of the table, Hand to Auto, and the selector turned to Off in the same instant as a remote start, then on the screen.
