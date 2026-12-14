# MIP task: find a good setting with a MIP and the simulation model

Activity book. Read a step, do it, and write your results and answers into the answer book (`answer_book.xlsx`). Unknown word? See "Words and symbols" at the end.

# Part A. Ideas and setup

## A1. What this task is about

In the simulation part of the project, you worked with a simulation model of the production line. A simulation model answers one question: what happens with this setting? You give it a lot size and four buffer sizes. It returns the output and the WIP of the line. It does not tell you which setting is the best.

Optimization answers the other question: which setting is the best? An optimization model compares all possible choices and returns the best one. To do this, it needs numbers that show how good each choice is.

Each tool alone is not enough.

| | Simulation model (Plant Simulation) | Optimization model (a MIP, solved by Gurobi) |
|---|---|---|
| The question it answers | What happens with this setting? | Which setting is the best? |
| What it knows | the whole line: machines, failures, conveyors, buffers | only small tables of numbers |
| Speed | slow: every setting needs its own simulation runs | fast: it compares all settings in one step |
| Its values are | measured | estimated |
| Weak point | too slow to try all settings | only as good as its tables |

In this task we combine the two tools. The simulation model delivers the numbers. The MIP uses these numbers to choose a setting. The simulation model checks this setting. Then the MIP numbers are corrected, and the MIP chooses again. We call this method the **MIP loop**.

In this task you learn:

- what a MIP is: decision variables, objective function, and constraints
- how a MIP and a simulation model work together in a loop
- how far you can trust the answer of such a loop

## A2. The problem and how we judge a setting

### The problem

The production line has five decisions: the lot size and the sizes of the buffers B1, B2, B5, and B6. One choice of all five is a **setting**. We write it as (lot size, B1, B2, B5, B6), for example (40, 12, 12, 12, 12).

In this task, the allowed values are:

| Decision | Allowed values | How many |
|---|---|---|
| lot size | 10, 15, 20, ..., 50 (steps of 5) | 9 |
| each buffer B1, B2, B5, B6 | 5, 6, 7, ..., 25 | 21 |

Every lot size can be combined with every size of every buffer. This gives 9 x 21 x 21 x 21 x 21 = 1,750,329 settings.

### How we judge a setting

The simulation model gives two results for a setting. PartsPerHour is the line output. WIPMean is the mean number of parts inside the line (work in process, WIP). We want a high output and a low WIP.

**Why do we normalize?** PartsPerHour is a number around 20 to 29. WIPMean is a number around 70 to 170. They have different units and scales. We cannot combine them into one score like this. We divide each result by its largest possible value. The result is a share between 0 and 1. This is called **normalizing**.

**U is the normalized output.** What is the largest possible output of the line? The line cannot make more parts than its slowest machine, the bottleneck.

- The bottleneck needs 110 seconds for one part. One hour has 3600 seconds. Without any stops, it makes 3600 / 110 = 32.73 parts per hour.
- The bottleneck is available 90 percent of the time. The rest is failure time. Over a long time, it makes 0.9 x 32.73 = 29.4545 parts per hour.

No setting can deliver more than 29.4545 parts per hour over a long time. We divide by this number: U = PartsPerHour / 29.4545. U says which share of the best possible output the line reaches. U = 0.80 means 80 percent. A single run can be slightly above 1 because the failures are random.

**W is the normalized WIP.** What is the largest possible WIP? The line cannot hold more parts than it has places. C is the number of places for parts:

- The machines and conveyors have 48 places.
- The buffers B1, B2, B5, and B6 have the sizes that you choose.
- Four more buffers inside the line cannot be changed. Each of them holds one lot. Together, they have 4 x lot size places.

This gives C = 48 + B1 + B2 + B5 + B6 + 4 x lot size. We divide by this number: W = WIPMean / C. W says which share of the places is filled on average. W = 0.45 means that 45 percent of the places are filled. C depends on the setting. A larger buffer or a larger lot size gives the line more places.

**The score.** score = 0.7 x U - 0.3 x W. A high U is good. A high W is bad. For this reason, W has a minus sign. Output has a weight of 0.7, and WIP has a weight of 0.3. A higher score is better.

Example with invented numbers. A setting (50, 10, 10, 10, 10) gives 23.56 parts per hour and a WIPMean of 130 parts. Then U = 23.56 / 29.4545 = 0.80. The line reaches 80 percent of the best possible output. C = 48 + 10 + 10 + 10 + 10 + 4 x 50 = 288, and W = 130 / 288 = 0.45. On average, 45 percent of the places are filled. The score is 0.7 x 0.80 - 0.3 x 0.45 = 0.425.

The model calculates U and W itself. Take them from the files. Your own division can differ in the last decimals. W is a share, not a number of parts.

## A3. The connection: the MIP loop

We cannot simulate all 1,750,329 settings. The MIP loop finds a good setting with a few hundred simulation runs. It has four parts. Figure 1 shows how they are connected.

**1. Tables.** We choose a starting point (the **base setting**) and simulate it. Then we change one decision at a time and simulate again. From the results, we build small tables. A table says what one decision does to U and W, for example what a larger buffer B2 adds to the output.

**2. MIP.** The MIP reads the tables and chooses the setting with the highest estimated score. It does not simulate anything. It only adds values from the tables. Its U, W, and score are **estimated** values. Section A4 shows the MIP.

**3. Simulation.** We simulate the setting proposed by the MIP. This gives the **measured** U, W, and score.

**4. Correction.** The estimated and the measured values differ. The difference is the error of the tables. We correct the table values that the MIP used. The rule for this is the **equal-split rule**. Section A5 shows it.

![Figure 1: The MIP loop](figures/fig_mip_loop.png)

Figure 1: The MIP loop

Parts 2 to 4 together are one **round**. The code and the Excel files call a round an iteration. In every round, the tables improve for the proposed setting, and the MIP may propose another setting. The loop stops when the MIP proposes a setting that was already simulated. The answer is the setting with the best measured score of all simulated settings.

In this activity, you do round 1 and round 2 yourself, one step at a time. You start each script by hand and correct the tables in Excel by hand. This shows you what every part does. Then you start the automatic loop. It does the same steps for all rounds, and you compare its first two rounds with your own.

## A4. The MIP

### The three building blocks

Every optimization model has three building blocks.

| Building block | General meaning | In this task |
|---|---|---|
| decision variables | what the model is free to choose | the lot size and the size of each buffer |
| objective function | the number that the model makes as large as possible (or as small as possible) | the estimated score |
| constraints | rules that every solution must keep | exactly one lot size, and exactly one size for each buffer |

A choice that keeps all constraints is a **feasible solution**. The feasible solution with the best value of the objective function is the **optimal solution**. A **solver** is a program that finds the optimal solution and proves that no better one exists. Our solver is Gurobi.

MIP stands for mixed-integer program. In a MIP, some variables must be whole numbers. In our MIP, every decision variable is a yes-or-no variable: 1 means yes, 0 means no. Such a variable is called **binary**. Each allowed lot size has one binary variable. Each allowed size of each buffer has one binary variable.

### The model in formulas

| Symbol | Meaning |
|---|---|
| **Sets** | |
| $K$ | the lot sizes 10, 15, ..., 50. The index is $k$ |
| $J$ | the buffers $B_1, B_2, B_5, B_6$. The index is $j$ |
| $M$ | the buffer sizes 5, 6, ..., 25. The index is $m$ |
| **Parameters (known numbers, here the table values)** | |
| $u_k$ | U of the line with lot size $k$ and all buffers at the base size (sheet `LotSizeTable`, column B) |
| $w_k$ | W in the same case (sheet `LotSizeTable`, column C) |
| $g_{jm}$ | change of U when buffer $j$ has size $m$ and not the base size (sheet `BufferOutputTable`) |
| $h_{jm}$ | change of W in the same case (sheet `BufferWipTable`) |
| **Decision variables** | |
| $z_k$ | 1 if lot size $k$ is chosen, 0 if not. There are 9 of them |
| $y_{jm}$ | 1 if buffer $j$ gets size $m$, 0 if not. There are 4 x 21 = 84 of them |
| **Calculated from the decision variables** | |
| $\hat{U}$, $\hat{W}$ | the estimated U and the estimated W of the chosen setting |

The estimated values of a choice:

$$
\hat{U} = \sum_{k \in K} u_k z_k + \sum_{j \in J} \sum_{m \in M} g_{jm} y_{jm} \tag{1}
$$

$$
\hat{W} = \sum_{k \in K} w_k z_k + \sum_{j \in J} \sum_{m \in M} h_{jm} y_{jm} \tag{2}
$$

The objective function:

$$
\max \quad 0.7 \hat{U} - 0.3 \hat{W} \tag{3}
$$

The constraints:

$$
\sum_{k \in K} z_k = 1 \tag{4}
$$

$$
\sum_{m \in M} y_{jm} = 1 \quad \text{for each buffer } j \in J \tag{5}
$$

$$
z_k \in \{0, 1\} \text{ for each } k \in K, \qquad y_{jm} \in \{0, 1\} \text{ for each } j \in J \text{ and } m \in M \tag{6}
$$

| Line | In words |
|---|---|
| (1) | The estimated U. A table value counts only when its variable is 1. With one chosen lot size and one chosen size for each buffer, $\hat{U}$ is the $u$ of the chosen lot size plus the four entries $g$ of the chosen sizes |
| (2) | The estimated W, in the same way with $w$ and $h$ |
| (3) | The objective function. The MIP makes the estimated score as large as possible |
| (4) | Exactly one lot size is chosen |
| (5) | Exactly one size is chosen for each buffer. These are four constraints, one for each buffer |
| (6) | Every decision variable is binary |

### A small example with invented numbers

A small line has two allowed lot sizes, 40 and 50, and one buffer B1 with two allowed sizes, 10 and 20. The base setting is lot size 50 with B1 at size 10. The lot size table holds U and W of the line for each lot size, with B1 at its base size. The buffer table holds the change of U and W against the base size 10. For this reason, its row for size 10 holds 0 in both columns. The tables are:

| Lot size $k$ | $u_k$ | $w_k$ |
|---|---|---|
| 40 | 0.85 | 0.50 |
| 50 | 0.80 | 0.45 |

| Size $m$ of B1 | $g_{B_1,m}$ | $h_{B_1,m}$ |
|---|---|---|
| 10 | 0 | 0 |
| 20 | 0.06 | 0.02 |

The MIP has four binary variables: $z_{40}$, $z_{50}$, $y_{B_1,10}$ and $y_{B_1,20}$. It has two constraints: $z_{40} + z_{50} = 1$ and $y_{B_1,10} + y_{B_1,20} = 1$. Four choices keep both constraints. These are the four feasible solutions:

| Lot size | B1 | $z_{40}$ | $z_{50}$ | $y_{B_1,10}$ | $y_{B_1,20}$ | $\hat{U}$ | $\hat{W}$ | Estimated score |
|---|---|---|---|---|---|---|---|---|
| 40 | 10 | 1 | 0 | 1 | 0 | 0.85 | 0.50 | 0.445 |
| 40 | 20 | 1 | 0 | 0 | 1 | 0.91 | 0.52 | 0.481 |
| 50 | 10 | 0 | 1 | 1 | 0 | 0.80 | 0.45 | 0.425 |
| 50 | 20 | 0 | 1 | 0 | 1 | 0.86 | 0.47 | 0.461 |

The calculation of the second row with (1), (2), and (3):

$$
\hat{U} = 0.85 \times 1 + 0.80 \times 0 + 0 \times 0 + 0.06 \times 1 = 0.91
$$

$$
\hat{W} = 0.50 \times 1 + 0.45 \times 0 + 0 \times 0 + 0.02 \times 1 = 0.52
$$

$$
0.7 \times 0.91 - 0.3 \times 0.52 = 0.481
$$

The second row has the highest estimated score. The optimal solution is lot size 40 with B1 at size 20.

With four feasible solutions, you can check each one by hand. The MIP of the real line has 1,750,329 feasible solutions. Gurobi finds the optimal one in less than one second. Optimal means: the best according to the tables. Only the simulation can say what the line really does.

## A5. The correction: the equal-split rule

The estimated score is only a calculation with table values. To see what the proposed setting really does, we simulate it. The simulation is the check of the estimate.

**How we simulate a setting.** The simulation runs in Plant Simulation, with your simulation model of the line. You do not click in Plant Simulation. A Python script does the work. It starts Plant Simulation in the background, writes the lot size and the buffer sizes of the setting into the model, and starts a run. In a run, the model imitates the production line over time: parts enter, machines work, set up, and fail, and buffers fill and empty. The run stops by itself when the model reaches its end time (25 days of production. The model resets its statistics after the first 5 days. The results describe the days 5 to 25). Then the script reads the two results of the model, PartsPerHour and WIPMean.

The machine failures happen at random. One run alone depends on chance. For this reason, we simulate every setting 10 times, with the seeds 1 to 10. A seed fixes the random events of a run: the same setting with the same seed gives the same result. We take the mean of the 10 runs. This gives the **measured** U, W, and score of the setting.

After the simulation, we have two values of U for the proposed setting: the estimated $\hat{U}$ from the tables and the measured $U$ from the simulation. The same holds for W. The differences are the **errors** of the tables:

$$
e_U = U - \hat{U}, \qquad e_W = W - \hat{W} \tag{7}
$$

A negative $e_U$ means: the tables promised more output than the simulation delivered. A negative $e_W$ means: the tables promised a fuller line than the simulation showed.

The estimate is a sum of several table values, see (1) and (2). We know the error of the sum. We do not know which table value is wrong. The equal-split rule gives every used table value the same part of the error. This part is the **share**.

Let $n$ be the number of decisions of the proposed setting that differ from the base setting. Only these decisions bring a change against the base setting. A decision that equals the base setting brings no change, and its table value is not corrected.

$$
\text{share of U} = \frac{e_U}{n}, \qquad \text{share of W} = \frac{e_W}{n} \tag{8}
$$

Every used table value gets its share:

$$
\begin{aligned}
u_k^{\text{new}} &= u_k + \frac{e_U}{n}, & w_k^{\text{new}} &= w_k + \frac{e_W}{n} \\
g_{jm}^{\text{new}} &= g_{jm} + \frac{e_U}{n}, & h_{jm}^{\text{new}} &= h_{jm} + \frac{e_W}{n}
\end{aligned} \tag{9}
$$

In (9), $k$ is the proposed lot size and $m$ is the proposed size of buffer $j$. Only the table values of decisions that differ from the base setting are corrected.

After the correction, the tables give exactly the measured U and W for this setting. The $n$ corrected table values each get the share $e_U / n$. Together, these shares form the full error $e_U$. The tables are now exact for this setting. For other settings they can be less exact than before.

### The small example, continued

The MIP proposed lot size 40 with B1 at size 20. We simulate this setting. Assume that the simulation measures $U = 0.83$ and $W = 0.50$.

| | U | W |
|---|---|---|
| estimated | 0.91 | 0.52 |
| measured | 0.83 | 0.50 |
| error, with (7) | -0.08 | -0.02 |

Both decisions differ from the base setting (lot size 50, B1 at 10). This gives $n = 2$. With (8), the share of U is -0.08 / 2 = -0.04, and the share of W is -0.02 / 2 = -0.01. With (9), four table values change:

| Table value | Old value | Share | New value |
|---|---|---|---|
| $u_{40}$ | 0.85 | -0.04 | 0.81 |
| $g_{B_1,20}$ | 0.06 | -0.04 | 0.02 |
| $w_{40}$ | 0.50 | -0.01 | 0.49 |
| $h_{B_1,20}$ | 0.02 | -0.01 | 0.01 |

Check: the new estimated U of this setting is 0.81 + 0.02 = 0.83. This is the measured U. The new estimated W is 0.49 + 0.01 = 0.50. This is the measured W.

The corrected tables are below. The changed values are bold. The row of lot size 50 and the row of size 10 keep their values, because the proposed setting did not use them.

| Lot size $k$ | $u_k$ | $w_k$ |
|---|---|---|
| 40 | **0.81** | **0.49** |
| 50 | 0.80 | 0.45 |

| Size $m$ of B1 | $g_{B_1,m}$ | $h_{B_1,m}$ |
|---|---|---|
| 10 | 0 | 0 |
| 20 | **0.02** | **0.01** |

Round 2 starts. The MIP decides again with the corrected tables. The four feasible solutions now have these estimated values:

| Lot size | B1 | $\hat{U}$ | $\hat{W}$ | Estimated score | Note |
|---|---|---|---|---|---|
| 40 | 10 | 0.81 | 0.49 | 0.420 | |
| 40 | 20 | 0.83 | 0.50 | 0.431 | simulated in round 1. The estimated score is now equal to the measured score |
| 50 | 10 | 0.80 | 0.45 | 0.425 | |
| 50 | 20 | 0.82 | 0.46 | 0.436 | the new optimal solution |

The MIP now proposes lot size 50 with B1 at size 20. This setting was not simulated yet. It is simulated in round 2, and the tables are corrected again.

## A6. The steps at a glance

Three programs work together. **Plant Simulation** runs the line model. **Gurobi** solves the MIP. **Excel** shows the tables and the results. Python scripts connect them.

| Step | What you do | Plant Simulation runs? | Gurobi runs? |
|---|---|---|---|
| 1 | Fill in the config | no | no |
| 2 | Create the first tables | yes | no |
| 3 | Let the MIP propose a setting | no | yes |
| 4 | Simulate the proposed setting | yes | no |
| 5 | Calculate the error | no | no |
| 6 | Correct the tables | no | no |
| 7 | Round 2: steps 3 to 6 again | yes | yes |
| 8 | Run the automatic loop | yes | yes |

## A7. Setup (once)

Do the setup of README-1 first, the file `README-1-PS-COM.md` in the project folder. It installs Python and the packages of the whole project, and it connects Python to your Plant Simulation model. Python controls Plant Simulation over an interface called COM. COM exists only on Windows.

README-1 prepares four things that this task uses:

| Part | What it does in this task |
|---|---|
| the folder `.venv` with the packages of `requirements.txt` | `gurobipy` solves the MIP. `openpyxl` reads and writes the Excel files. `pywin32` starts and controls Plant Simulation |
| your model in the folder `model` | your copy of the line model with the methods `Callback`, `SendState`, and `StartRunFF`. The MIP task simulates this model |
| the file `src/ps_com/config.py` | tells Python which model to load (`MODEL_FILE`), which frame, and which license |
| the end time of your model | 25 days, with the statistics reset after 5 days (EventController, tab Settings) |

The test of README-1, `python .\src\ps_com\ps_com.py`, must run without an error before you start this task.

**The software and its licenses.** Two programs of this task need a license. Both licenses are free for you.

| Software | What it does here | How you get it | License |
|---|---|---|---|
| Plant Simulation (Siemens) | runs the simulation model of the line | You have it from the simulation part of the course. If you need it again, download the student version from the Siemens page "Tecnomatix Plant Simulation Student Download" | the free student license. At the first start, choose the option "I am a student and want to use a free student license". With this license, a model can have at most 80 objects. The line model works with it |
| Gurobi | solves the MIP | the command `python -m pip install -r requirements.txt` of README-1 installs Gurobi as the Python package `gurobipy` (today version 14) | the package brings a free license for small models: at most 2000 variables and 2000 constraints. Our MIP has 93 variables and 5 constraints. You need no registration |

Gurobi also offers a free academic license without these limits. You do not need it for this task. But if an older academic license (version 13 or older) is on your computer, gurobipy 14 stops with the message "license is for version 13". Then request a new academic license. It also works for older versions. To get it, register as an academic user on the Gurobi website, connect your computer to the university network, and request a "Named-User Academic" license in the user portal.

**Test your setup.** Open the script `src/mip_loop/make_tables.py` in the IDE and press the Run button. The config is still empty. The script must stop with this line:

```
Please correct the file src/mip_loop/config.py: BASE_SETTING is empty. Fill it in (step 1 of the activity book).
```

Then Python and the packages work. Any other message says what is missing.

## A8. The files

The scripts are in the folder `src/mip_loop`.

| File | What it is | What happens when you run it |
|---|---|---|
| `config.py` | your settings. You change this file in the steps 1, 4, and 7 | it is not run. The four scripts read it |
| `make_tables.py` | creates the first tables (step 2) | simulates the settings that the config asks for and writes the tables to Excel |
| `mip_model.py` | the MIP (step 3) | reads the tables from Excel, lets Gurobi solve the MIP, and writes the proposed setting to Excel |
| `simulate_setting.py` | simulates settings of your choice (step 4) | simulates each setting that you list in the config and writes the measured values to Excel |
| `run_mip_loop.py` | the automatic loop (step 8) | does all rounds alone: MIP, simulation, correction, again and again |
| folder `helpers` | code that the scripts use | you do not need to open it |

The scripts write their Excel files into the folder `results/mip_loop/run1`. You will open these files:

| File in `results/mip_loop/run1` | Written by | Content |
|---|---|---|
| `first_tables_runs_plant_simulation.xlsx` | `make_tables.py` | the results of the simulated settings, one row for each setting |
| `mip_input_plant_simulation.xlsx` | `make_tables.py` | the tables that the MIP reads. You change it by hand in step 6 |
| `mip_output.xlsx` | `mip_model.py` | the setting that the MIP proposes, with its estimated values |
| `simulated_settings.xlsx` | `simulate_setting.py` | the measured values of the settings that you simulated |
| `mip_loop_results_equal_split_simulated_plant_simulation.xlsx` | `run_mip_loop.py` | all rounds of the automatic loop |

Your answers go into the **answer book**, the file `answer_book.xlsx`. You get it together with this activity book. Its sheet `Answers` has one row for each question. Its sheets `Table 1`, `Table 2`, and `Table 3` hold the three tables of this activity. No script reads or writes the answer book. You can keep it open all the time.

The scripts also keep every simulation run in a **store**: `results/mip_loop/sim_cache_plant_simulation.json`. A setting that is in the store is not simulated again.

# Part B. The activity

Answer each question as you go. Some questions ask for a prediction. Write the prediction down before you go on.

Five rules for all steps:

- Write every answer into the answer book. Write your team name, and the name and surname of each team member, into its first sheet. You can copy numbers from the result files and paste them into the answer book.
- To run a script, open it in the IDE and press the Run button.
- Close Plant Simulation before you run a script. The script starts Plant Simulation itself.
- Save your changes in Excel before you run a script. A script cannot write a file that is open in Excel. If it stops with "Cannot write", close this file in Excel and run the script again.
- Write numbers with six decimals. Small differences in the last decimals come from rounding. A difference below 0.0001 counts as equal.

## Step 1. Fill in the config

**Why.** The tables need a starting point and a plan: which settings do we simulate?

**What you do.** Open `src/mip_loop/config.py`. Fill in the three lines marked FILL IN. Save the file. Do not change the lines below the block SETTINGS TO SIMULATE in this task.

| Line | Value | Meaning |
|---|---|---|
| `BASE_SETTING` | `(50, 10, 10, 10, 10)` | the base setting: lot size 50 and all four buffers at size 10. These are the starting values of the model. Every table is measured against it |
| `SIMULATED_LOTS` | `[10, 20, 30, 40]` | the lot sizes that we simulate. During these runs the four buffers stay at the base size 10 |
| `SIMULATED_SIZES` | `[5, 15, 20, 25]` | the buffer sizes that we simulate, for one buffer at a time. The lot size and the other three buffers stay at the base setting |

We change one decision at a time and leave the other four at the base setting. Then we see what this one decision does. Values not in the lists are not simulated.

Every setting is simulated 10 times, with the seeds 1 to 10 (see section A5). The line `SIM_SEEDS` in the config holds these seeds. Do not change it.

**Q1.** How many settings will be simulated with these entries, and how many simulation runs is this? Fill in the calculation in the answer book.

*Answer book `answer_book.xlsx`, sheet `Answers`: Q1 in rows 13 to 16.*

## Step 2. Create the first tables

**Why.** The MIP needs tables that say what each decision does to U and W. We get them from the simulation.

**What you do.** Open the script `src/mip_loop/make_tables.py` in the IDE and press the Run button. It takes a few minutes.

**What happens.** The script starts Plant Simulation in the background and loads the model. You see no Plant Simulation window. For each setting of step 1, it does 10 runs, one for each seed from 1 to 10. A seed fixes the random events of a run, for example, the machine failures. Two runs with the same setting and the same seed give the same result. For each run, Python passes the setting and the seed to the model, starts the simulation, waits for it to finish, and reads PartsPerHour, WIPMean, U, and W from the model. The script takes the mean of the 10 runs. At the end, it closes Plant Simulation and writes two Excel files. You can stop the script with Ctrl+C in the terminal. The finished settings are in the store.

**What you see in the terminal.** One line for each simulated setting. Example with invented numbers:

```
(40, 10, 10, 10, 10)     PartsPerHour  25.32  WIPMean  125.0  score 0.4505   (simulated now, 50 runs so far)
```

| Piece of the line | Meaning |
|---|---|
| `(40, 10, 10, 10, 10)` | the simulated setting: lot size 40, all buffers at 10 |
| `PartsPerHour 25.32` | the output of this setting, mean of its 10 runs |
| `WIPMean 125.0` | the WIP of this setting, mean of its 10 runs |
| `score 0.4505` | the score of this setting, calculated from U and W |
| `simulated now` | Plant Simulation ran these 10 runs just now. "read from the stored results" means: the 10 runs come from the store |
| `50 runs so far` | the number of runs up to this line |

The last lines show the number of settings and runs, and the names of the two written files. The two numbers must match your answer to Q1.

**Open and read** `results/mip_loop/run1/first_tables_runs_plant_simulation.xlsx`. It has one row for each simulated setting. Row 2, the first row under the header, is the base setting.

| Columns | Meaning |
|---|---|
| A, B: changed decision, value | which decision was changed against the base setting, and to which value |
| C to G: lot_size, B1, B2, B5, B6 | the simulated setting |
| H, I: PartsPerHour (mean), WIPMean (mean) | the two results of the model, mean of the 10 runs |
| J, K: measured U, measured W | the normalized values of this setting |
| L, M: change of U against the base, change of W against the base | U and W of this row minus U and W of the base setting |
| N: measured score | the score of this setting |

**Open and read** `results/mip_loop/run1/mip_input_plant_simulation.xlsx`. It holds the tables that the MIP reads.

| Sheet | Content |
|---|---|
| `Settings` | the two weights of the score, 0.7 and 0.3 |
| `LotSizeTable` | one row for each lot size 10, 15, ..., 50. Column B is u: the U of the line with this lot size and all buffers at the base size 10. Column C is w: the W in the same case |
| `BufferOutputTable` | one row for each buffer, one column for each size 5 to 25. An entry says how much U changes when this buffer has this size and not the base size 10 |
| `BufferWipTable` | the same layout for the change of W |

**How the tables are made from the simulated settings.** The file `mip_input_plant_simulation.xlsx` has a value for every allowed lot size and buffer size. Only some of them were simulated. Its yellow cells hold simulated values. The white cells are calculated.

| Table | Yellow cells (simulated) | White cells (not simulated) |
|---|---|---|
| `LotSizeTable` | u and w are the measured U and W of the row with this lot size in `first_tables_runs_plant_simulation.xlsx` | the value lies on the straight line between its two yellow neighbors |
| `BufferOutputTable`, `BufferWipTable` | the entry is the column "change of U against the base" (or W) of the row with this buffer size in `first_tables_runs_plant_simulation.xlsx`. The base size 10 has the entry 0, because there is no change | the value lies on the straight line between its two yellow neighbors |

Example with invented numbers. The lot sizes 20 and 30 are simulated and give U = 0.84 and U = 0.90. Lot size 25 is not simulated. It lies in the middle. Its u is (0.84 + 0.90) / 2 = 0.87. For a buffer, sizes 15 and 20 are simulated and give changes of 0.030 and 0.050. Size 16 is one of five steps from 15 to 20. Its entry is 0.030 + (0.050 - 0.030) / 5 = 0.034.

**Q2.** Follow two numbers from `first_tables_runs_plant_simulation.xlsx` to `mip_input_plant_simulation.xlsx`.

- a. The lot size table. Take the measured U of lot size 20 and of lot size 30 from `first_tables_runs_plant_simulation.xlsx` (sheet `FirstTableRuns`, the rows with lot_size 20 and 30) and calculate their mean. Then read u of lot size 25 in `mip_input_plant_simulation.xlsx` (sheet `LotSizeTable`, the row of lot size 25, column B). Are the last two values equal? Why?
- b. The buffer table. Take the measured U of the base setting (`first_tables_runs_plant_simulation.xlsx`, row 2) and the measured U with B2 at size 25 (the row with B2 = 25) and calculate their difference. Then read the entry of B2 at size 25 in `mip_input_plant_simulation.xlsx` (sheet `BufferOutputTable`, row B2, column of size 25). Are the last two values equal?

**Q3.** Look at `first_tables_runs_plant_simulation.xlsx`. Which single change gives the highest measured score? Is it a lot size or a buffer?

*Answer book `answer_book.xlsx`, sheet `Answers`: Q2 in rows 18 to 27, and Q3 in row 28.*

## Step 3. Let the MIP propose a setting

**Why.** The file `mip_input_plant_simulation.xlsx` now says what each decision does. Its three sheets `LotSizeTable`, `BufferOutputTable`, and `BufferWipTable` are the MIP tables. The MIP uses them to choose the best setting.

**What the MIP is.** The MIP is the model of section A4. It has one binary variable for each lot size and one for each size of each buffer. It must choose exactly one lot size and exactly one size for each buffer. For a choice, it adds the table values with (1) and (2). Gurobi finds the choice with the highest estimated score (3).

**What you do.** Open the script `src/mip_loop/mip_model.py` in the IDE and press the Run button.

**What happens.** Plant Simulation is not started. Nothing is simulated in this step. The script reads the weights and the three tables from `mip_input_plant_simulation.xlsx`. It builds the MIP and lets Gurobi solve it. It writes the proposed setting and its estimated values to `mip_output.xlsx`.

**What you see in the terminal.** First, the name of the file with the tables (`mip_input_plant_simulation.xlsx`), then the Gurobi log, then the result of the script. The most important lines of the log:

| Line of the Gurobi log | Meaning |
|---|---|
| `Restricted license - for non-production use only` | this line is normal. It names the license for small models that comes with the package |
| `Optimize a model with ... rows, ... columns` | the size of the MIP. Rows are constraints. Columns are variables |
| `Variable types: ... continuous, ... integer (... binary)` | the kinds of variables. A binary variable is a yes-or-no variable |
| `Presolve removed ... rows and ... columns` | before the search, Gurobi makes the model smaller. It removes what is already decided |
| `Explored ... nodes ... in ... seconds` | how much search was needed, and the solution time. A node is one step of the search |
| `Optimal solution found` | Gurobi has found the optimal solution and has proved that no better one exists |
| `Best objective ...` | the value of the objective function for the optimal solution. Here this is the estimated score. A number like `6.3e-01` means 0.63 |

After the log, the script prints the proposed lot size, the proposed buffer sizes, and the estimated U, W, and score.

**Q4.** Read the Gurobi log and answer three questions:

- a. How many rows (constraints) and columns (variables) does the model have?
- b. How many variables are binary?
- c. Which line tells you that the solution is the best one?

This MIP is very easy. Each table can be decided alone, and Gurobi needs no search. A solver is needed when a rule links the decisions.

**Open and read** `results/mip_loop/run1/mip_output.xlsx`.

| Sheet | Content |
|---|---|
| `Summary` | the proposed setting (cells B4 to B8), the estimated U (B9), the estimated W (B10), and the estimated score (B11) |
| `z` | the 9 lot size variables. The chosen lot size has a 1, all others have a 0 |
| `y` | the 84 buffer variables. In each row, the chosen size has a 1 |

"Estimated" means: calculated from the tables. No simulation has checked these numbers yet. The estimated U can be above 1. This is not an error in the file. Keep it in mind for Q5.

**Table 1.** The answer book `answer_book.xlsx` has a record of round 1 and round 2: the sheet `Table 1`. Row 7 is round 1, and row 8 is round 2. You fill it step by step. Each step shows the cells of this step.

Write the proposal of the MIP and its estimated values into the answer book `answer_book.xlsx`, sheet `Table 1`, row 7 (round 1):

| Column | Cell | Where you find the value |
|---|---|---|
| Lot size | B7 | `mip_output.xlsx`, sheet `Summary`, cell B4 |
| B1 | C7 | `mip_output.xlsx`, sheet `Summary`, cell B5 |
| B2 | D7 | `mip_output.xlsx`, sheet `Summary`, cell B6 |
| B5 | E7 | `mip_output.xlsx`, sheet `Summary`, cell B7 |
| B6 | F7 | `mip_output.xlsx`, sheet `Summary`, cell B8 |
| Estimated U | G7 | `mip_output.xlsx`, sheet `Summary`, cell B9 |
| Estimated W | H7 | `mip_output.xlsx`, sheet `Summary`, cell B10 |
| Estimated score | I7 | `mip_output.xlsx`, sheet `Summary`, cell B11 |

The other columns of this row follow in steps 4 and 5.

**Q5.** Prediction. In step 4, you simulate the proposed setting. Will the measured score be equal to the estimated score, higher, or lower? Give a reason. Think of how the tables were measured.

*Answer book `answer_book.xlsx`, sheet `Answers`: Q4 in rows 30 to 32, and Q5 in row 33. Sheet `Table 1`: cells B7 to I7 (round 1).*

## Step 4. Simulate the proposed setting

**Why.** The estimated score is only a calculation. The tables were measured with one changed decision at a time. The proposed setting changes several decisions together. This setting was never simulated in step 2. Only a new simulation can say what really happens.

**What you do.**

1. Use the setting that the MIP proposed in step 3. It is in the answer book `answer_book.xlsx`, sheet `Table 1`, cells B7 to F7, and in `mip_output.xlsx`, sheet `Summary`, cells B4 to B8.
2. Open `src/mip_loop/config.py`. Find the line `SETTINGS_TO_SIMULATE`. It is the list of settings that you want to simulate.
3. Write the five numbers of the proposed setting into this line, in this order:

| Position | Decision | Cell in `mip_output.xlsx` |
|---|---|---|
| 1st number | lot size | B4 |
| 2nd number | B1 | B5 |
| 3rd number | B2 | B6 |
| 4th number | B5 | B7 |
| 5th number | B6 | B8 |

   The line has this form: `SETTINGS_TO_SIMULATE = [(lot size, B1, B2, B5, B6)]`. Write your five numbers in place of the five names. Keep the brackets and the commas.

4. Save the config. Then open the script `src/mip_loop/simulate_setting.py` in the IDE and press the Run button. This script simulates the settings of the line `SETTINGS_TO_SIMULATE`. It takes less than one minute.

**What happens.** The script starts Plant Simulation in the background, simulates the setting with the seeds 1 to 10, closes Plant Simulation, and writes `simulated_settings.xlsx`. Gurobi is not used.

**What you see in the terminal.** One line for the setting (as in step 2), then the measured U, measured W, and measured score.

**Open and read** `results/mip_loop/run1/simulated_settings.xlsx`.

| Sheet | Content |
|---|---|
| `Summary` | one row for the setting: PartsPerHour and WIPMean (mean of the 10 runs), the measured U (cell I2), the measured W (J2), the measured score (K2), and the smallest and largest score of the 10 runs |
| `Runs` | one row for each of the 10 runs |

"Measured" means: the value comes from the simulation.

Write the measured values into the same row: answer book `answer_book.xlsx`, sheet `Table 1`, row 7:

| Column | Cell | Where you find the value |
|---|---|---|
| Measured U | J7 | `simulated_settings.xlsx`, sheet `Summary`, cell I2 |
| Measured W | K7 | `simulated_settings.xlsx`, sheet `Summary`, cell J2 |
| Measured score | L7 | `simulated_settings.xlsx`, sheet `Summary`, cell K2 |

**Q6.** Is the measured score higher or lower than the estimated score? Was your prediction in Q5 right? Were the tables too optimistic or too pessimistic? Is the proposed setting better than the base setting (`first_tables_runs_plant_simulation.xlsx`, row 2)?

**Q7.** Look at the sheet `Runs`. How far apart are the smallest and the largest score of the 10 runs? What does this say about a result from a single run?

*Answer book `answer_book.xlsx`, sheet `Answers`: Q6 in row 35, and Q7 in row 36. Sheet `Table 1`: cells J7 to L7 (round 1).*

## Step 5. Calculate the error

**Why.** You now have two values of U for the same setting: the estimated U from the tables and the measured U from the simulation. Their difference is the **error** of the tables. The same holds for W.

Why are the tables wrong? Each table value is true when only this one decision changes. The MIP adds these values for several changed decisions. But the effects overlap. For example, two larger buffers can remove the same waiting time, and it can be removed only once.

**The equal-split rule.** Section A5 explains the rule. In short:

- error = measured value minus estimated value, see (7)
- n is the number of decisions of the proposed setting that differ from the base setting
- share = error divided by n, see (8)

**What you do.** Take the estimated and the measured values from the answer book `answer_book.xlsx`, sheet `Table 1`, row 7. Calculate the five numbers of step 5: the two errors, n, and the two shares. Write them into the same row.

The five numbers go into the same row: answer book `answer_book.xlsx`, sheet `Table 1`, row 7:

| Column | Cell | How you calculate it |
|---|---|---|
| Error of U | M7 | measured U minus estimated U: J7 - G7 |
| Error of W | N7 | measured W minus estimated W: K7 - H7 |
| n | O7 | the number of decisions that differ from the base setting |
| Share of U | P7 | error of U divided by n: M7 / O7 |
| Share of W | Q7 | error of W divided by n: N7 / O7 |

A negative error of U means: the tables promised more output than the simulation delivered. A negative error of W means: the tables promised a fuller line than the simulation showed.

**Example with invented numbers.** The MIP proposes (40, 12, 20, 10, 15).

| | U | W |
|---|---|---|
| estimated | 0.94 | 0.489 |
| measured | 0.86 | 0.449 |
| error = measured minus estimated | -0.08 | -0.040 |

Four decisions differ from the base setting (50, 10, 10, 10, 10): the lot size, B1, B2, and B6. B5 has size 10, as in the base setting. This gives n = 4. The share of U is -0.08 / 4 = -0.02. The share of W is -0.040 / 4 = -0.010.

**Q8.** Why do we divide the error by n, and not always by 5?

*Answer book `answer_book.xlsx`, sheet `Answers`: Q8 in row 38. Sheet `Table 1`: cells M7 to Q7 (round 1).*

## Step 6. Correct the tables

**Why.** The tables should reflect the measurements. We add the share to every table value that the MIP used for its proposal. After this, the tables give exactly the measured U and W for this setting.

**Which cells you change.** The MIP used one row of `LotSizeTable` and one entry for each buffer in the two buffer tables. If all five decisions differ from the base setting, you change ten cells:

| Sheet of `mip_input_plant_simulation.xlsx` | Which cell | How many | What you add |
|---|---|---|---|
| `LotSizeTable` | the row of the proposed lot size, column B (u) | 1 | share of U |
| `LotSizeTable` | the row of the proposed lot size, column C (w) | 1 | share of W |
| `BufferOutputTable` | for each buffer: its row, in the column of its proposed size | 4 | share of U |
| `BufferWipTable` | for each buffer: its row, in the column of its proposed size | 4 | share of W |

A decision that is equal to the base setting was not counted in n. Do not change its cells.

Some of these cells are yellow. This is wanted. The single values were right, but their sum was wrong. The measured values stay in `first_tables_runs_plant_simulation.xlsx`.

To find a cell in `LotSizeTable`, look for the lot size in column A. In the buffer tables look for the buffer in column A and for the size in row 1.

**Table 2.** The answer book `answer_book.xlsx` has the sheet `Table 2` for the cells that you change in round 1. Its rows 5 to 14 hold the ten cells: the u and the w of the proposed lot size, and the entries of B1, B2, B5, and B6 at their proposed sizes in `BufferOutputTable` and in `BufferWipTable`. Columns A and B name the table value and its sheet. You fill in columns C to F: the cell, the old value, the share, and the new value. Rows 17 to 20 hold the two checks.

**What you do.**

1. Open `results/mip_loop/run1/mip_input_plant_simulation.xlsx` and the answer book `answer_book.xlsx`, sheet `Table 2`.
2. For each of the rows 5 to 14 of the sheet `Table 2`, find the cell in `mip_input_plant_simulation.xlsx`. Column B names the sheet, and column A says which value. Write the cell name into column C and the old value into column D. The old value is the value that the cell holds now, before your correction.
3. Calculate new value = old value + share. Use the share of U for `LotSizeTable` column B and for `BufferOutputTable`. Use the share of W for `LotSizeTable` column C and for `BufferWipTable`. A negative share makes the value smaller. Write the share into column E and the new value into column F of the sheet `Table 2`.
4. Type each new value into its cell, with six decimals. Use the decimal sign of your Excel (point or comma). A number aligns to the right side of its cell. A text aligns to the left side.
5. Save `mip_input_plant_simulation.xlsx`.

Do not run `make_tables.py` again in this folder. It rewrites the first tables, and you must retype your corrections.

**Example with invented numbers** (continued from step 5). The proposal is (40, 12, 20, 10, 15). The share of U is -0.02, and the share of W is -0.010. Lot size 40 is in row 8. Size 12 is in column I, size 20 is in column Q, and size 15 is in column L. B5 is at the base size 10. Its cells stay as they are. Eight cells change:

| Table value | Sheet | Cell | Old value | Share | New value |
|---|---|---|---|---|---|
| u of lot size 40 | `LotSizeTable` | B8 | 0.8500 | -0.0200 | 0.8300 |
| w of lot size 40 | `LotSizeTable` | C8 | 0.5000 | -0.0100 | 0.4900 |
| B1 at size 12 | `BufferOutputTable` | I2 | 0.0050 | -0.0200 | -0.0150 |
| B2 at size 20 | `BufferOutputTable` | Q3 | 0.0600 | -0.0200 | 0.0400 |
| B6 at size 15 | `BufferOutputTable` | L5 | 0.0250 | -0.0200 | 0.0050 |
| B1 at size 12 | `BufferWipTable` | I2 | 0.0020 | -0.0100 | -0.0080 |
| B2 at size 20 | `BufferWipTable` | Q3 | -0.0030 | -0.0100 | -0.0130 |
| B6 at size 15 | `BufferWipTable` | L5 | -0.0100 | -0.0100 | -0.0200 |

Check of the example: the new values for U are 0.8300 - 0.0150 + 0.0400 + 0.0050 = 0.8600. This is the measured U of the example.

**Check yourself.** Add your new u of the proposed lot size and your four new entries of `BufferOutputTable` for the proposed sizes. The sum must be equal to your measured U. Do the same check for W with your new w and your four new entries of `BufferWipTable`. Write the two sums and the two measured values into the answer book `answer_book.xlsx`, sheet `Table 2`, cells F17 to F20.

**Q9.** Prediction for step 7: will the MIP propose the same setting again with your corrected tables? Give a reason.

*Answer book `answer_book.xlsx`, sheet `Answers`: Q9 in row 40. Sheet `Table 2`: cells C5 to F14 (the ten cells) and F17 to F20 (the checks).*

## Step 7. Round 2

**Why.** The tables are now better at one point. The MIP may now find another setting that looks best.

**What you do.** Repeat steps 3 to 6 with the corrected tables. Split the work: one of you calculates the U values, one the W values, and one types and checks the two sums.

1. Open the script `src/mip_loop/mip_model.py` in the IDE and press the Run button. It reads your changed file `mip_input_plant_simulation.xlsx`. Write the new proposal and its estimated values into the answer book `answer_book.xlsx`, sheet `Table 1`, cells B8 to I8 (round 2).
2. Open the config. Put the new proposed setting after the first one in `SETTINGS_TO_SIMULATE`, separated by a comma. The line then has this form: `SETTINGS_TO_SIMULATE = [(setting of round 1), (setting of round 2)]`. Each setting has five numbers in the order of step 4: lot size, B1, B2, B5, B6. Save the config. Then open the script `src/mip_loop/simulate_setting.py` in the IDE and press the Run button. The first setting is read from the store. The new setting is in row 3 of the sheet `Summary`: cells I3, J3, K3. Write the measured values into the sheet `Table 1`, cells J8 to L8.
3. Calculate the errors, n, and the shares as in step 5. Write them into the sheet `Table 1`, cells M8 to Q8.
4. Change the cells of the new proposed setting in `mip_input_plant_simulation.xlsx` as in step 6. Write the cells into the answer book `answer_book.xlsx`, sheet `Table 3`. It has the same rows and columns as the sheet `Table 2`. Save the file. Do the two checks of step 6 again.

Round 2 fills the row of round 2: answer book `answer_book.xlsx`, sheet `Table 1`, row 8. The columns are the same as in round 1:

| Columns | Cells | Where you find the values |
|---|---|---|
| proposed setting and estimated values | B8 to I8 | the second run of `mip_model.py`: `mip_output.xlsx`, sheet `Summary`, cells B4 to B11 |
| measured values | J8 to L8 | `simulated_settings.xlsx`, sheet `Summary`, cells I3, J3, and K3 (row 3 is the new setting) |
| errors, n, and shares | M8 to Q8 | your calculation, as in step 5 |

**Table 3.** The sheet `Table 3` of the answer book `answer_book.xlsx` holds the cells that you change in round 2: rows 5 to 14 for the ten cells, columns C to F for the cell, the old value, the share, and the new value, and rows 17 to 20 for the checks.

**Q10.** After the MIP: which decisions changed compared to round 1? Look at the cells that you corrected and at their neighbors in `mip_input_plant_simulation.xlsx`. Why did the MIP move?

**Q11.** After the simulation: is the measured score of round 2 higher than in round 1? Which setting is the best you have measured so far?

*Answer book `answer_book.xlsx`, sheet `Answers`: Q10 in row 42, and Q11 in row 43. Sheet `Table 1`: cells B8 to Q8 (round 2). Sheet `Table 3`: cells C5 to F14 (the ten cells) and F17 to F20 (the checks).*

## Step 8. Run the automatic loop

**Why.** You have done two rounds by hand. The code does the same steps much faster and continues until nothing new comes out.

**What you do.** Open the script `src/mip_loop/run_mip_loop.py` in the IDE and press the Run button. It takes a few minutes.

**What happens.** The script starts again from the first tables. It takes their runs from the store. It does not read or change your file `mip_input_plant_simulation.xlsx`. In each round, it solves the MIP, simulates the proposed setting, calculates the errors, and corrects its tables with the equal-split rule. It stops when the MIP proposes a setting that this loop has already simulated (in the first tables or in an earlier round of this run), or after `MAX_ITERATIONS` rounds (a line of the config). Your two rounds by hand do not stop it: the loop reads their results from the store and goes on. The answer of the loop is the setting with the best measured score among all simulated settings.

**What you see in the terminal.** First, the settings of the first tables, read from the stored results. Then, for each round (which the code calls an iteration), two lines: the MIP proposal with its estimated score, and the simulated result. The Gurobi log is not shown in the loop. The last lines give the reason for the stop and the answer.

**Open and read** `results/mip_loop/run1/mip_loop_results_equal_split_simulated_plant_simulation.xlsx`.

| Sheet | Content |
|---|---|
| `Summary` | the answer: the best setting with its PartsPerHour, WIPMean, and measured score, the measured score of the base setting, the number of rounds and simulation runs, and why the loop stopped |
| `Iterations` | one row for each round: proposed setting, estimated and measured U, W, and score, errors, n, shares, and the best score so far |
| `LotSizeTable`, `BufferOutputTable`, `BufferWipTable` | the tables after all corrections |
| `FirstTableRuns` | the runs of the first tables, as in `first_tables_runs_plant_simulation.xlsx` |

**Q12.** Compare the rows for iteration 1 and iteration 2 in the sheet `Iterations` (Excel rows 2 and 3) with the answer book `answer_book.xlsx`, sheet `Table 1`, rows 7 and 8. The sheet `Iterations` has the columns of the sheet `Table 1` in the same order. Its column A is called iteration (the code calls a round an iteration). It has two more columns, PartsPerHour and WIPMean, after the measured score, and three more at the end. Are the values equal? If not, find your mistake.

**Q13.** Answer five questions:

- a. How many rounds with a simulation did the loop do?
- b. How many simulation runs does the method need in total, for the first tables and the rounds together? The first tables are your answer to Q1. Each round adds 10 runs. The sheet `Summary` shows the total.
- c. Which setting is the answer of the loop, and what is its measured score? The answer is the setting with the best measured score of all simulated settings. Find it in the sheet `Summary`. Check it in the sheet `Iterations`: find the largest value in the column "measured score".
- d. In which round did the loop find this setting?
- e. How much better is its measured score than the score of the base setting?

**Q14.** Make a chart in Excel with the estimated score and the measured score of all rounds (sheet `Iterations`). Click the header of column I, hold Ctrl, click the header of column L, and insert a line chart. Copy the chart into the answer book, because a new run of the loop writes the results file again. What do you see?

*Answer book `answer_book.xlsx`, sheet `Answers`: Q12 in row 45, Q13 in rows 46 to 50, and Q14 in row 51. Paste the chart of Q14 next to its answer.*

**What the loop can tell you, and what it cannot.**

- The answer is the best of the simulated settings. The other settings of the 1,750,329 were never simulated.
- Gurobi proves which setting is the best for the tables. It proves nothing about the real line.
- The loop stops when the MIP has no new proposal. This is not a proof that no better setting exists.
- The answer can come from any round, including an early one. The later rounds test whether the corrected tables lead to a better setting.
- The tables add single effects. They cannot store that two buffers do the same job.

**Q15.** Write your conclusion in five lines: the answer of the loop with its measured score, PartsPerHour, and WIPMean, the gain against the base setting, one weakness of the method, and one thing that surprised you.

*Answer book `answer_book.xlsx`, sheet `Answers`: Q15 in row 52.*

**When you are finished.** Your instructor tells you what to hand in. Keep the answer book and the folder `results`. If you have time, try other lists in step 1 under a new `RUN_NAME`. Each additional lot size costs 10 runs. Each additional buffer size costs 40 runs.

# Help

- When a script stops, read its last lines in the terminal. They say what to do.
- "Please correct the file src/mip_loop/config.py": the rest of the line names the wrong entry.
- "The table file has a problem": a cell of `mip_input_plant_simulation.xlsx` is empty or holds a text. The message names the sheet and the cell.
- `make_tables.py` writes `mip_input_plant_simulation.xlsx` again with the first tables. A file with your corrections is kept as `mip_input_plant_simulation_previous.xlsx`.
- For an experiment of your own, change `RUN_NAME` in the config. The results then go to a new folder with this name.

# Words and symbols

| Word or symbol | Meaning |
|---|---|
| setting | one choice of the five decisions, written as (lot size, B1, B2, B5, B6) |
| base setting | the setting from which the tables start: (50, 10, 10, 10, 10) |
| run | one simulation of one setting with one seed |
| seed | a number from 1 to 10 that fixes the random events of a run |
| store | the file that keeps every simulation run. A setting in the store is not simulated again |
| PartsPerHour, WIPMean | the two results of the simulation model: output per hour and mean work in process |
| U, W | normalized output and normalized WIP, shares that lie normally between 0 and 1 |
| C | the number of places for parts in the line. C = 48 + B1 + B2 + B5 + B6 + 4 x lot size |
| score | 0.7 x U - 0.3 x W |
| u, w | the values of `LotSizeTable`: U and W at a lot size, with all buffers at the base size |
| table file | the file `mip_input_plant_simulation.xlsx` with the tables that the MIP reads. The messages of the scripts use this word |
| estimated | calculated by the MIP from the tables |
| measured | result of the simulation |
| error | measured value minus estimated value |
| n | the number of decisions of a setting that differ from the base setting |
| share | error divided by n |
| equal-split rule | every used table value gets the same share of the error |
| round, iteration | one pass: MIP proposal, simulation, error, correction. This book says round, the code says iteration |
| MIP | mixed-integer program: an optimization model with whole-number variables. Here they are yes-or-no variables |
| decision variable | something that the MIP is free to choose. Here: yes or no for each lot size and for each size of each buffer |
| binary variable | a variable that is 1 (yes) or 0 (no) |
| objective function | the number that the MIP makes as large as possible. Here: the estimated score |
| constraint | a rule that every solution must keep. Here: exactly one lot size, exactly one size for each buffer |
| feasible solution | a choice that keeps all constraints |
| optimal solution | the feasible solution with the best value of the objective function |
| solver | a program that finds the best solution of an optimization model. Here: Gurobi |
| interpreter | the Python program that runs the scripts. Here: the one in the folder `.venv` |
| COM | the Windows interface over which Python controls Plant Simulation |
