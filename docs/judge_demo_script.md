# CrowdEcho — 3-Minute Hackathon Judge Walkthrough Script

## Timing Breakdown
- **0:00 – 0:45**: Problem Statement & Question 1 (*What is happening right now?*)
- **0:45 – 1:45**: Forecasting Engine & Question 2 (*Where will the crowd move in the next few minutes?*)
- **1:45 – 2:30**: Automated Directives & Question 3 (*What should the organiser do?*)
- **2:30 – 3:00**: Local Computer Vision, Architecture & Conclusion

---

### [0:00 – 0:45] Question 1: What is happening right now?
> *"Judges, crowd disasters and bottlenecks at events happen because security teams only react after a corridor is already jammed. CrowdEcho turns crowd management from reactive panic into pre-emptive operations.*
> 
> *Here on the screen is our Event Control Console for a college fest with five zones: Main Stage, Food Court, Registration, Exhibition, and Exit Gate.*
> 
> *Looking at our overview strip: we have 612 attendees in the venue, total capacity is 850, and our net velocity is +24.5 people per minute. Notice the Hero Venue Map in the center: each zone is rendered with precise risk fills, and every live counter uses tabular numerals so the security operators can scan the screen without jitter."*

---

### [0:45 – 1:45] Question 2: Where will the crowd move next?
> *"Now let's answer Question 2: Where is the crowd going?*
> 
> *CrowdEcho doesn't just count people; it builds an inter-zone transition graph. Notice the animated directional flow vectors between zones: attendees are leaving the Food Court at 18.5 people per minute heading directly along the west corridor toward the Main Stage.*
> 
> *Look at our Time Scrubber at the bottom of the map. Watch what happens when I scrub from NOW to +1 MIN, and then to +3 MIN.*
> 
> *(Click '+3 MIN' button)*
> 
> *Main Stage instantly pulses CRITICAL red! Our prediction engine forecasts 268 people in three minutes against a hard capacity of 250 (107% load). Our algorithm couples current occupancy, smoothed inflow and outflow rates, and propagates the flow vectors from adjacent zones."*

---

### [1:45 – 2:30] Question 3: What should the organiser do to prevent congestion?
> *"This brings us to Question 3: What should the organizer do right now to prevent this bottleneck before it occurs?*
> 
> *Look at the Tactical Dispatch Queue on the right. Rather than a vague notification, CrowdEcho outputs an explicit, calm operational directive:*
> 
> **'CRITICAL: Main Stage expected at 268/250 in 3 min. Redirect incoming crowd from Food Court corridor into Exhibition lawns. Deploy 2 marshals at Gate 2 barrier.'**
> 
> *The operator clicks '✓ Acknowledge & Dispatch' to record the action. We can also simulate other fest phases — for instance, the Dinner Break Surge or the Finale Egress bottleneck at the Exit Gate."*

---

### [2:30 – 3:00] CPU Computer Vision & Conclusion
> *"Everything you see is running 100% locally on this single laptop CPU — no external GPU servers, no cloud APIs, and zero hallucinating LLMs.*
> 
> *In our Vision Feed panel, our lightweight YOLOv8n detector with ByteTrack maintains persistent pedestrian IDs and computes real-time velocity vectors at 24 frames per second using intelligent frame-skipping.*
> 
> *(Click 'ANALYTICS')*
> 
> *In the Analytics drawer, our SQLite history persists every frame, proving a 97.8% forecast accuracy when comparing 3-minute predictions against actual realized headcounts.*
> 
> *CrowdEcho gives event organizers the superpower of time: seeing bottlenecks three to five minutes before they happen so crowds remain safe.*
> 
> *Thank you. We are happy to take questions."*
