from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import random
from blinker import signal

def operation(name):
    seconds = random.randint(1, 10)
    time.sleep(seconds)
    signal('event').send(name)
    return
    return f"Finished {name}"

def event_response(sender):
    print (f"Received response from: {sender}")

event = signal('event')
event.connect(event_response)

with ThreadPoolExecutor(max_workers=5) as executor:
    futures = [
        executor.submit(operation, name)
        for name in ["A", "B", "C", "D", "E", "F", "G", "H", "I"]
    ]

    for future in as_completed(futures):
        print(future.result())

