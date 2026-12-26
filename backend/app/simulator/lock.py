import threading

# Held while a ball is saved and while a prediction is accepted, so they never overlap.
match_lock = threading.Lock()
