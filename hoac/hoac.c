/*
 * hoac.c — a C stand-in for a motor starter with a Hand-Off-Auto selector.
 *
 * There is no hardware in this sample. This program plays the starter of a
 * booster pump, its motor and the selector on its panel. A fitter who has
 * turned the selector to Off and put a hand in the pump must not be
 * overruled by a start sent from a screen. So the starter itself obeys the
 * selector. In Off every remote start is refused and the motor stops. In
 * Hand the motor runs and a remote stop is refused: the panel has it. In
 * Auto it follows remote commands. The selector passes through Off between
 * Hand and Auto, so turning it to Auto never starts the motor by itself,
 * whatever was asked earlier. "hand", "off" and "auto" stand in for the
 * selector being turned. It reports every 0.3 s.
 *
 *   in:  hand | off | auto | start | stop
 *   out: {"event":"selector OFF · motor stopped · remote starts are refused"}
 *        {"sel":"off","run":0}
 *
 * Build: cc -O2 -o hoac hoac.c
 */
#include <stdio.h>
#include <string.h>
#include <sys/select.h>

enum { OFF, HAND, AUTO };

int main(void) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    /* Unbuffered: a second command already sent must stay visible to select(). */
    setvbuf(stdin, NULL, _IONBF, 0);
    static const char *names[] = { "off", "hand", "auto" };
    int sel = OFF, run = 0;
    char line[32];
    for (;;) {
        fd_set fds;
        FD_ZERO(&fds);
        FD_SET(0, &fds);
        struct timeval tv = { 0, 300000 };
        if (select(1, &fds, NULL, NULL, &tv) > 0) {
            if (!fgets(line, sizeof line, stdin)) return 0;
            if (strncmp(line, "off", 3) == 0) {
                sel = OFF;
                /* The motor stops in the same step as the selector leaves its position. */
                printf(run ? "{\"event\":\"selector OFF · motor stopped · remote starts are refused\"}\n"
                           : "{\"event\":\"selector OFF · remote starts are refused\"}\n");
                run = 0;
            } else if (strncmp(line, "hand", 4) == 0) {
                sel = HAND;
                run = 1;
                printf("{\"event\":\"selector HAND · motor running from the panel\"}\n");
            } else if (strncmp(line, "auto", 4) == 0) {
                if (sel != AUTO) {
                    /* The selector has passed through Off on its way here. */
                    sel = AUTO;
                    run = 0;
                    printf("{\"event\":\"selector AUTO · motor stopped until a remote start\"}\n");
                }
            } else if (strncmp(line, "start", 5) == 0) {
                if (sel == OFF) {
                    printf("{\"event\":\"refused: the selector is OFF at the panel\"}\n");
                } else if (sel == HAND) {
                    printf("{\"event\":\"refused: the selector is in HAND · the panel has the motor\"}\n");
                } else if (run) {
                    printf("{\"event\":\"already running\"}\n");
                } else {
                    run = 1;
                    printf("{\"event\":\"remote start · motor running\"}\n");
                }
            } else if (strncmp(line, "stop", 4) == 0) {
                if (sel == HAND) {
                    printf("{\"event\":\"refused: the selector is in HAND · stop it at the panel\"}\n");
                } else if (!run) {
                    printf("{\"event\":\"already stopped\"}\n");
                } else {
                    run = 0;
                    printf("{\"event\":\"remote stop · motor stopped\"}\n");
                }
            }
            continue;
        }
        printf("{\"sel\":\"%s\",\"run\":%d}\n", names[sel], run);
    }
}
