#!/usr/bin/env python3
"""hand-off-auto: the motor starter itself obeys its panel selector: in Off every remote start is refused and the motor stops, in Hand it runs and a remote stop is refused, in Auto it follows remote commands, and turning the selector to Auto never starts the motor by itself."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from appplayer import AppPlayer  # noqa: E402
from mcpclient import Server  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.join(HERE, "starter_server")
CAP = os.path.join(HERE, "captures")
SERVER_ID = "com.makemind.sample.hand_off_auto"
MAIN = os.path.join(SERVER, "bin", "server.dart")
S = "starter: "
IN_OFF = "refused: the selector is OFF at the panel"
TO_AUTO = "selector AUTO · motor stopped until a remote start"
STARTED = "remote start · motor running"
OFF_STOPPED = "selector OFF · motor stopped · remote starts are refused"
TO_HAND = "selector HAND · motor running from the panel"
HAND_STOP = "refused: the selector is in HAND · stop it at the panel"
NEVER = "reports with the motor running and the selector in OFF: 0"


def until(s, test, tries=100):
    for _ in range(tries):
        st = s.call("ha.state")
        if test(st):
            return st
        time.sleep(0.1)
    raise AssertionError(st)


def ask(s, tool, answer, status, selector):
    s.call(tool)
    return until(s, lambda st: st["log"] and st["log"][-1]["line"] == S + answer and st["status"] == status
                 and st["selector"] == "selector at the panel: " + selector)


def stays(s, status):
    time.sleep(0.9)
    assert s.call("ha.state")["status"] == status


# The rule, over MCP. The server is started by its absolute path from a folder of no meaning.
with Server(["dart", "run", MAIN], cwd="/") as s:
    until(s, lambda st: st["status"] == "stopped" and st["selector"] == "selector at the panel: OFF")
    ask(s, "ha.start", IN_OFF, "stopped", "OFF")
    ask(s, "ha.auto", TO_AUTO, "stopped", "AUTO")
    stays(s, "stopped")                                             # Auto alone starts nothing
    ask(s, "ha.stop", "already stopped", "stopped", "AUTO")
    ask(s, "ha.start", STARTED, "RUNNING", "AUTO")
    ask(s, "ha.start", "already running", "RUNNING", "AUTO")
    ask(s, "ha.off", OFF_STOPPED, "stopped", "OFF")                 # the panel stops it
    ask(s, "ha.start", IN_OFF, "stopped", "OFF")
    ask(s, "ha.auto", TO_AUTO, "stopped", "AUTO")                   # back in Auto: the earlier start is not remembered
    stays(s, "stopped")
    ask(s, "ha.start", STARTED, "RUNNING", "AUTO")
    ask(s, "ha.stop", "remote stop · motor stopped", "stopped", "AUTO")
    ask(s, "ha.hand", TO_HAND, "RUNNING", "HAND")
    ask(s, "ha.stop", HAND_STOP, "RUNNING", "HAND")
    ask(s, "ha.start", "refused: the selector is in HAND · the panel has the motor", "RUNNING", "HAND")
    ask(s, "ha.auto", TO_AUTO, "stopped", "AUTO")                   # Hand to Auto passes through Off
    ask(s, "ha.start", STARTED, "RUNNING", "AUTO")
    s.call("ha.off")                                                # the selector turned and a start sent in the same instant
    s.call("ha.start")
    st = until(s, lambda st: st["log"][-1]["line"] == S + IN_OFF and st["status"] == "stopped")
    assert st["log"][-2]["line"] == S + OFF_STOPPED, st
    stays(s, "stopped")
    assert s.call("ha.state")["never"] == NEVER

# The same on the screen.
ap = AppPlayer()
ap.register_server(SERVER_ID, "Hand Off Auto", server_dir=SERVER)
ap.restart()
ap.open_server(SERVER_ID)
ap.wait_text("MILLBROOK WATERWORKS · BOOSTER PUMP 3")
ap.wait_exact("selector at the panel: OFF", timeout=20)
ap.tap("Remote start")
ap.wait_exact(S + IN_OFF, timeout=10)
ap.expect_text("stopped")
ap.expect_text(NEVER)
ap.shot(f"{CAP}/01_remote_start_refused_selector_off.png")
ap.tap("Stand-in: selector to AUTO")
ap.wait_exact(S + TO_AUTO, timeout=10)
ap.tap("Remote start")
ap.wait_exact("RUNNING", timeout=10)
ap.tap("Stand-in: selector to OFF")
ap.wait_exact(S + OFF_STOPPED, timeout=10)
ap.wait_exact("stopped", timeout=10)
ap.tap("Stand-in: selector to AUTO")
ap.wait_exact("selector at the panel: AUTO", timeout=10)
time.sleep(1.0)
ap.expect_text("stopped")
ap.expect_text(NEVER)
ap.shot(f"{CAP}/02_back_in_auto_and_still_stopped.png")
print("hand-off-auto: a remote start was refused with the selector in Off; in Auto it ran; turning the selector to Off "
      "stopped it and turning it back to Auto did not start it again")
