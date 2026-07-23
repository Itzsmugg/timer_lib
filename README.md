# timer_lib

A modding library providing threaded, pausable timers for Borderlands 3, Borderlands 4 and Tiny Tina's Wonderlands.

- one-shot and repeating timers, no engine tick needed
- optional auto pause and resume when a menu or the game pauses
- pause, resume and cancel any timer by name
- MIT license allows you to bundle the lib into your mod, so players don't need to add extra dependencies and edit it however you like.

```python
from timer_lib import set_interval, set_timeout


def tick():
    print("tick")


set_interval(tick, 1.0, auto_pause=True, identifier="heartbeat")
set_timeout(lambda: print("boom"), 5.0, auto_pause=False)
```
