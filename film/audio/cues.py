"""Writes cues.json: every visible action worth a sound, in film seconds."""
import json, os
C = """
2.02 print One part
2.63 print found late
3.17 hit fault glow comes on at the empty site
5.46 print BuildReady title prints
10.00 whoosh push to the title
10.76 tick trace frame closes round the 25-unit title
13.72 whoosh camera follows the trace to the due date
14.32 land trace frame on the due date
15.12 print Build date
15.96 whoosh camera follows the trace to the CSV
16.24 land trace frame on the CSV
16.78 print BOM
17.75 print file name
19.98 print sample BOM note
21.92 whoosh back to the toolbar
22.92 click apps button
23.42 click BuildReady BOM check
23.50 whoosh page scrolls to the panel
24.02 tick trace frame on build quantity
24.20 tick 2 is typed
24.52 tick 5 is typed
25.10 tick trace frame on Re-check BOM
25.52 click Re-check BOM
25.76 whoosh drop to the rules
26.30 hit 13
28.78 whoosh trace leaves the frame
29.62 print Blocked; the needle swings 29.4 to 30.5
30.30 hit 53 prints
30.50 land needle settles, lamp red
31.00 whoosh the real panel slides up
31.22 land the real panel
31.86 tick critical 5 framed
33.90 whoosh table scrolls
34.74 tick reason column lit
35.34 tick order-by column lit
35.92 whoosh on to the SHT21 row
36.32 whoosh the row wipes off the chip
36.56 land SHT21 card
37.96 print Obsolete
38.80 whoosh travel to the empty BME280 site
39.90 tick trace to the BME280 row
40.72 hit 26 weeks
42.60 print 0 in stock
44.02 print order by 2026-08-11
45.80 whoosh travel to the antenna pad
47.62 print No supplier
48.78 whoosh whip along the board to the plan
50.05 tick trace reaches step 1
50.70 whoosh the list closes to a strip
51.40 tick step 1 framed
51.46 print Replace
51.92 print SHT21
52.86 whoosh list scrolls to step 2
53.14 print Move the date
53.20 tick step 2 framed
53.56 print 4 parts
54.14 print or find stock
54.96 whoosh list scrolls to step 5
55.28 tick step 5 framed
55.48 print 2nd source
55.82 print 6 parts
57.12 whoosh the strip opens to the whole list
57.52 click Track risky parts as sub-tasks
58.04 whoosh parent sheet leaves, sub-tasks come in
60.46 tick trace frame on BUILD-4
60.98 click BUILD-4
61.05 whoosh into BUILD-4
61.80 whoosh page scrolls to the facts
62.34 tick facts framed
63.08 tick order-by row framed
64.16 tick done-when list framed
64.90 tick trace leaves the list
65.04 whoosh trace leads the camera back to the panel
65.70 tick trace reaches the button
65.86 click Track risky parts again
66.10 whoosh up to the banner
66.60 land green banner
66.76 print 9 already tracked
68.30 whoosh down to Post readiness check
69.00 click Post readiness check
69.45 whoosh page moves to the comment
70.04 land comment lands, verdict framed
71.92 whoosh push into 53/100
72.50 hit match cut to Rovo
73.50 whoosh pull back to the Rovo answer
74.95 land panel board slides in
73.98 print Rovo agent
75.64 print same engine
75.90 tick trace joins the two scores
77.04 print same answer
78.95 whoosh to the confirm message
79.64 tick the question framed
81.50 tick what it will create framed
81.42 print Says what it will create
83.40 print Waits for a yes
83.60 tick Shall I proceed framed
85.00 whoosh sheet slides away, two boards
85.74 print Blocked
86.74 print Ready
88.20 whoosh project page
88.62 land project page lands
88.76 tick blocked row framed
89.74 tick gateway row framed
91.08 whoosh first order-by lifts off the page
91.52 land first order-by
93.10 whoosh sheet leaves, the stack
95.03 land layer 1 UI Kit panels
96.32 land layer 2 Jira REST API
99.17 land layer 3 Forge storage
100.31 land layer 4 Rovo agent
102.44 land layer 5 engine
104.22 print No data leaves Atlassian
105.40 hit enclosure lid shuts (starts to move 104.10)
107.47 land BME280 seats
107.80 tick red fault goes out
108.07 land status LED turns green
107.76 print BuildReady
108.50 print tagline
109.56 print before build day
110.50 print address
110.95 print credits
"""
L = [l.split(" ", 2) for l in C.strip().splitlines()]
L += [[f"{26.34 + 1.38 * (98 + 68 * i) / 914:.2f}", "tick", f"rule {i + 1} of 13 prints"] for i in range(13)]
L += [[f"{58.45 + .16 * i:.2f}", "land", f"BUILD-{i + 3} lands"] for i in range(9)]
L.sort(key=lambda x: float(x[0]))
json.dump([{"t": float(t), "what": w, "kind": k} for t, k, w in L], open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cues.json"), "w"), indent=0)
print(len(L), "cues")
