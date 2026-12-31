"""Record the positional arguments that a tox environment received."""

import json
import sys

env_name = sys.argv[1]
with open("posargs-{}.json".format(env_name), "w") as record:
    json.dump(sys.argv[2:], record)
