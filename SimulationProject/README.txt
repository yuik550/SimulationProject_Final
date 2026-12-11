MODELING AND SIMULATION PROJECT
================================

Requirements
------------
Python 3.8 or newer. Tkinter is included with the standard python.org Windows installer.
No third-party packages are required.

Run the GUI
-----------
1. Extract the ZIP file.
2. Open the SimulationProject folder.
3. Open Command Prompt in this folder.
4. Run:  python main.py

Run automated tests
-------------------
python -m unittest -v test_simulation

Project files
-------------
main.py             Tkinter GUI for the five simulation models.
simulation.py       Probability distributions, random digits and simulation logic.
test_simulation.py  Automated regression tests.
Team_Members.docx   Team names and university IDs (complete all members before submission).

Important model behavior and course alignment
----------------------------------------------
1. Single Server:
   FCFS queue. The first customer arrives at time 0, as in the single-server lab example.
   Arrival, service begin/end, waiting, time in system and server idle measures are reported.

2. Multi Server (Able-Baker):
   The first arrival is sampled from the interarrival distribution, matching the Able-Baker
   example in Lab 3. Server 1 (Able) is selected when both servers are idle. If both are busy,
   the customer waits for the server that becomes available first. Each server has its own
   service-time distribution. Default customer count is 15, matching the example.

3. Inventory (M,N):
   Defaults match Lab 4: 28 days, beginning inventory 12, review every 7 days,
   reorder threshold 6, fixed order quantity 10, daily demand probabilities
   0.33, 0.25, 0.20, 0.12, 0.10, and lead-time probabilities 0.30, 0.50, 0.20.
   Backorders are allowed. At the end of each review period, an order of 10 is placed
   when ending on-hand inventory is 6 or less. An order placed at the end of day t with
   lead time L is received at the start of day t+L+1. The optional initial pending order
   arrival input should remain 0 for the course example. Optional cost fields are zero
   by default because Lab 4's worked example reports inventory and shortage statistics,
   not costs.

4. Newspaper Seller:
   Defaults match Section 5: 20 days, purchase quantity 70, cost 0.33, selling price 0.50,
   salvage 0.05, lost profit 0.17, and Good/Fair/Poor and demand distributions.
   Revenue is based on papers actually sold: min(demand, purchased quantity) * selling price.
   Profit = revenue - purchase cost - lost profit + salvage.

5. Event Scheduling:
   Uses a Future Event List. Departures at a time are processed before arrivals at the same
   time. The table includes LQ, LS, checkout line, FEL, S (cumulative system time of departed
   customers), N (number of departures), F (departed customers whose time in system is >= 5),
   B (busy time), queue area and MQ (maximum queue length).
   The first event is an arrival at time 0, following the lecture initialization example.

Probability distributions
-------------------------
Each distribution independently supports Equal or Different probabilities.
Different probabilities must be non-negative and sum to 1. Random digits are mapped to
the cumulative probability intervals. An optional seed makes a run reproducible.

Notes
-----
- The exact inventory order-arrival convention follows the worked Lab 4 day numbering:
  lead time L placed at end of day t arrives at start of day t+L+1.
- For the Newspaper Seller, the worked example's day-1 revenue is $30 for demand 60,
  because only 60 of the 70 purchased papers are sold.
- Complete the Word team-member document with 3-5 members from the same TA.
