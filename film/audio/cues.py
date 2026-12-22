"""Writes cues.json: every visible action worth a sound, in film seconds."""
import json, os
C = """
3.17 hit fault glow comes on at the empty site
5.46 print BuildReady title prints
10.00 whoosh push to the title
11.05 tick trace starts under 25 units
13.72 whoosh camera follows the trace to the due date
14.30 land via ring on the due date
15.12 print Build date
15.85 whoosh camera follows the trace to the CSV
16.50 land via ring on the CSV
16.78 print BOM
17.75 print file name
19.98 print sample BOM note
21.92 whoosh back to the toolbar
22.92 click apps button
23.42 click BuildReady BOM check
23.50 whoosh page scrolls to the panel
25.52 click Re-check BOM
25.76 whoosh drop to the rules
26.30 hit 13
28.78 whoosh trace leaves the frame
29.62 print Blocked; the needle swings 29.4 to 30.5
30.30 hit 53 prints
30.50 land needle settles, lamp red
31.80 print 5 critical parts
33.90 whoosh table scrolls
34.74 tick reason column lit
35.34 tick order-by column lit
35.92 whoosh on to the SHT21 row
36.30 whoosh table closes to the SHT21 row
37.96 print Obsolete
38.80 whoosh travel to the empty BME280 site
39.90 tick trace to the BME280 row
40.72 hit 26 weeks
42.60 print 0 in stock
44.02 print order by 2026-08-11
45.80 whoosh travel to the antenna pad
47.62 print No supplier
48.80 whoosh trace leaves for the plan
49.40 tick next steps tab lit
51.44 tick step 1 lit
53.12 tick step 2 lit
55.18 tick step 5 lit
57.52 click Track risky parts as sub-tasks
58.10 whoosh sheet moves to the sub-tasks
60.98 click BUILD-4
61.05 whoosh into BUILD-4
61.80 whoosh page scrolls to the facts
62.88 tick order-by row lit
63.91 tick done-when list lit
65.40 whoosh back to the panel
65.86 click Track risky parts again
66.10 whoosh up to the banner
66.50 land 0 part sub-tasks created
68.62 whoosh down to Post readiness check
69.05 click Post readiness check
69.45 whoosh page moves to the comment
70.10 land comment verdict lit
72.05 whoosh push into 53/100
72.50 hit match cut to Rovo
73.00 whoosh pull back to the Rovo answer
74.95 land panel board slides in
75.45 tick trace joins the two scores
76.00 print same engine
78.95 whoosh to the confirm message
81.37 tick what it will create lit
83.35 whoosh push to Shall I proceed
83.75 land Shall I proceed holds
85.00 whoosh sheet slides away, two boards
85.74 print Blocked
86.74 print Ready
88.20 whoosh project page
89.69 tick gateway row lit
91.10 whoosh push to first order-by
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
L += [[f"{26.34 + 2.08 * (98 + 68 * i) / 914:.2f}", "tick", f"rule {i + 1} of 13 prints"] for i in range(13)]
L += [[f"{58.45 + .16 * i:.2f}", "land", f"BUILD-{i + 3} lands"] for i in range(9)]
L.sort(key=lambda x: float(x[0]))
json.dump([{"t": float(t), "what": w, "kind": k} for t, k, w in L], open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cues.json"), "w"), indent=0)
print(len(L), "cues")
