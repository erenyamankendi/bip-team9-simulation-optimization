# Plant Simulation <-> COM interface

Set up Python, configure the COM interface, and implement two SimTalk methods. Python controls the experiments; Plant Simulation executes each run and calculates its KPIs.

## 1 Prepare the environment

Use Windows with Python, VS Code with the Python extension, and Plant Simulation installed. The project has been used with Python 3.13.5 and Plant Simulation 2504 Student.

### Check or install Python

Open PowerShell and check whether Python is available:

```powershell
python --version
```

You should see a version such as `Python 3.13.5`. If the command is not found or opens the Microsoft Store, also try `py -3.13 --version` to check for an existing Python 3.13 installation.

If Python 3.13 is missing:

1. Download and install the **Python Install Manager** from [python.org](https://www.python.org/downloads/windows/).
2. Open a new PowerShell terminal and install Python 3.13:

   ```powershell
   py install 3.13
   py -3.13 --version
   ```

See the [official Windows installation instructions](https://docs.python.org/3/using/windows.html) if the commands are unavailable after installation.

### Create the project environment

Open the project in VS Code. Run these PowerShell commands from the project root. If `python --version` selects another version, use `py -3.13 -m venv .venv` for the first command:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
```

The prompt should start with `(.venv)`.

### Set the project interpreter in VS Code

1. Open the project root folder in VS Code.
2. Press **Ctrl+Shift+P** and run **Python: Select Interpreter**.
3. Select the interpreter in `.venv`. If it is not listed, choose **Enter interpreter path**, then browse to `.\.venv\Scripts\python.exe`.
4. Close the current terminal and open a new one. With automatic environment activation enabled, its prompt should start with `(.venv)`.

VS Code remembers the interpreter selection for this workspace and uses it for running Python files. Repeat these steps when setting up the project on another computer.

Verify the interpreter in the new terminal:

```powershell
python -c "import sys; print(sys.executable)"
```

The printed path should end with `BIP\.venv\Scripts\python.exe`.

## 2 Configure the shared COM interface

Edit [src/ps_com/config.py](../src/ps_com/config.py):

| Setting | What to check |
| --- | --- |
| `MODEL_FILE` | Path to your working copy of the `.spp`. Found automatically: the single `.spp` in folder `model`, whatever its name |
| `MODEL_FRAME` | Full frame path in PS Class Library Tree,`.Models.XXXX` |
| `LICENSE`, `PROGID` | License type and installed Plant Simulation version |
| `EVENT_CONTROLLER` | Name of the frame's EventController |
| `CALL_BACK`, `SEND_STATE`, `START_FF` | Method names to implement |
| `VISIBLE`, `SUPPRESS_3D` | Display options |
| `RUN_TIMEOUT`, `POLL_INTERVAL` | Maximum waiting time and polling interval, in seconds |

The timeout does **not** set the simulation horizon; configure the end time and statistics warm-up in the model.

## 3 Implement the Plant Simulation methods

Work in a copy of the model. Create or adapt `Callback` and `SendState` in the configured frame, using SimTalk 2.0. The skeletons below are incomplete: implement the TODOs before running Python.

Python performs this sequence for every evaluation:

```text
Set seed -> reset model -> Callback(settings) -> start StartRunFF -> wait until stopped -> read SendState
```

`Init` and other controls must preserve the settings supplied by `Callback`. Python handles resets, starts and seed selection; neither method should start another experiment or increment the seed.

### Method StartRunFF

Implement this method to allow performing a simulation in full speed.
Will be called by python to start the simulation.

```text
//===========================================
// StartRunFF is called by python script
// to start a simulation run
// 1. Argument Animation on/off: false
// 2. Argument Simlation in real time on/off: false
//===========================================
EventController.start(false,false)
```

### Method Callback skeleton

Python supplies one integer array in the order `[lot_size, B1, B2, B5, B6]`. SimTalk array indices start at 1.

```text
//===========================================
// Method is called by python script
// before starting a new simulation run
// provides an array with settings
// values[1] -> lotsize
// values[2] -> B1 capacity
// values[3] -> B2 capacity
// values[4] -> B5 capacity
// values[5] -> B6 capacity
//===========================================
param values: integer[]

print "=================================================="
print "Recieved values for next run: ", values
print "Executing run ..."

//===========================================
// before changing buffer capacity 
// assure that no parts are there
// use .deleteMovables for relevant buffers
//===========================================


//===========================================
// Set new values for next run
//===========================================

```

### Method SendState skeleton

Python reads this method through COM after the simulation stops. Following the supplied model method, declare a `json` return value. COM must expose it as JSON text that Python can parse with `json.loads()`.

```text

//===========================================
// Method is called by python script
// after the simulation run
// returns a json message with all results
//===========================================
// Return value data type
-> json
//===========================================

//===========================================
// Declare necessary variables
//===========================================
var message : json
var capacity : integer
var machines : object[]  // array
...

//===========================================
// Calculate normalized WIPMean
//===========================================
// Determine total capacity of machines, buffers, 
// and conveyorsof 
// Hint: 
// (1) create an array of M, B, C objects
// (2) loop arrays to sum up all capacities
// (3) Calculate normalized WIPMean
//===========================================
capacity := 0
...
...



//===========================================
// Calcutale normalized PartsPerHours
//===========================================
// Determine maximal output of system = bottleneck
// to calculate normalized PartsPerHour
// Hint:
// (1) Identify the bottleneck machine
// (2) Calculate bottleneck parts per hour (static)
// (3) Calcuate normalized PartsPerHour
//===========================================
...


//===========================================
// Create json message with both KPIs
// see target json structure
//===========================================
message["XXX"] := value
...

//===========================================
// Return the json message 
//===========================================
print "Sending back results:"
print message
result := message
```

Target JSON structure (example values; populate them from the actual simulation run):

```json
{
  "wip_mean_normalized": 0,
  "wip_mean": 0,
  "parts_per_hour_normalized": 0.6878481773777333,
  "parts_per_hour": 20.260255406398688,
  "lot_size": 25,
  "B1": 15,
  "B2": 15,
  "B5": 15,
  "B6": 15,
  "seed": 1
}
```

Keep these key names and numeric value types. The current Python wrapper rejects nonpositive throughput or mean WIP, so the example's zero WIP values will not pass its run validation.

### SimTalk reference for Method SendState

Use the following language constructs and object attributes to implement the calcuation of values required for the json structure.  
 `WIPMean`, `PartsPerHour`, and `Lotsize` are variables defined in this model, rather than built-in SimTalk functions.

| Construct or attribute | Purpose and example |
| --- | --- |
| `-> json` | Declares that the method returns a JSON value. |
| `var name: type` | Declares a local variable, for example `var message: json` or `var capacity: integer`. The method also uses `real` and `object`. |
| `object[]` | Declares an array of object references, for example `var machines: object[]`. |
| `[M1, M2, ...]` | Creates an array containing references to model objects. |
| `array.xDim` | Gives the number of entries in the one-dimensional arrays used here. |
| `array[index]` | Accesses an array entry; indexing starts at 1. |
| `for var i := 1 to array.xDim` ... `next` | Iterates over the objects in an array. |
| `:=` | Assigns a value, for example `capacity := 0`. |
| `object.capacity` | Reads an object's capacity, used when adding up resource capacities and reporting buffer settings. |
| `object.procTime` | Accesses the selected machine's processing-time setting. Check its configuration when deriving a throughput reference. |
| `object.Failures.Failure.Availability` | Reads the availability percentage of the failure entry named `Failure` in this model. Verify the entry name in your model. |
| `1:00:00` | A time literal representing one hour, used to express a throughput reference in parts per hour. |
| `message["key"] := value` | Adds or updates a named field in the JSON object. |
| `EventController.RandomNumbersVariant` | Reads the random-number variant set by Python; report it as `seed`. |
| `print` | Prints diagnostic information in Plant Simulation; it does not transmit the result to Python. |
| `result := message` | Sets the method's return value in the supplied implementation. The skeleton uses `return message` to return the JSON value directly. |

Choose the bottleneck object to match the model; `bottleneck := M1` in the reference code is a model-specific choice. Build the normalization from the current resource attributes and check denominators before dividing.

## 4 Test the COM interface

Save the model changes, then test the interface (start from project root directory):

```powershell
python .\src\ps_com\ps_com.py
```

This runs two settings with seed 1 and closes Plant Simulation. Check that the JSON contains all required keys, echoes the requested settings and seed, and reports valid raw and normalized KPIs.
- Check the output in the command shell in VS Code
- Activate the console and check the output in Plant simulation
