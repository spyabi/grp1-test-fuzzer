target1/
target2/
test_fuzzer/
├── fuzzer.py
├── executor.py
├── mutator.py
├── corpus.py
├── config.py
├── frida_hook.js
├── seeds/
├── findings/

get into venv
python3 fuzzer.py --driver drivers/ipv4_blackbox.json
python3 fuzzer.py --driver drivers/json_whitebox.json

