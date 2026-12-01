#!/bin/bash
# Grades /app/resolver.py and writes the reward to /logs/verifier/reward.txt.
# If grading itself breaks, no reward is written, so the trial errors
# instead of silently scoring zero.

mkdir -p /logs/verifier
chmod 700 /logs/verifier
# Submitted code runs as "nobody" and must not read the hidden seed.
chown -R root:root /tests
chmod -R o-rwx /tests
rm -f /logs/verifier/reward.txt

python3 /tests/verify.py /app/resolver.py --out /logs/verifier/reward.txt \
    > /logs/verifier/report.txt 2>&1
rc=$?
if [ "$rc" -ne 0 ]; then
    echo "grader failure (exit $rc), no reward written" >&2
    rm -f /logs/verifier/reward.txt
    exit 3
fi
