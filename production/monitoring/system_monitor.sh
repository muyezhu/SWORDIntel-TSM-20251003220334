#!/bin/bash
# TSM System Monitor - MONITOR Agent
# 5-User Production System Monitoring

LOG_FILE="production/logs/system_monitor.log"
mkdir -p "$(dirname "$LOG_FILE")"

while true; do
    TIMESTAMP=$(date -Iseconds)

    # System metrics
    CPU_USAGE=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | sed 's/%us,//')
    MEMORY_INFO=$(free -m | grep Mem)
    MEMORY_USED=$(echo $MEMORY_INFO | awk '{print $3}')
    MEMORY_TOTAL=$(echo $MEMORY_INFO | awk '{print $2}')
    MEMORY_PERCENT=$(( MEMORY_USED * 100 / MEMORY_TOTAL ))

    DISK_USAGE=$(df production | tail -1 | awk '{print $5}' | sed 's/%//')

    # Log system metrics
    echo "$TIMESTAMP | SYSTEM | CPU: ${CPU_USAGE}% | Memory: ${MEMORY_PERCENT}% | Disk: ${DISK_USAGE}%" >> "$LOG_FILE"

    # Check thresholds
    if [ "${MEMORY_PERCENT}" -gt "75" ]; then
        echo "$TIMESTAMP | ALERT | High memory usage: ${MEMORY_PERCENT}%" >> "$LOG_FILE"
    fi

    if [ "${DISK_USAGE}" -gt "85" ]; then
        echo "$TIMESTAMP | ALERT | High disk usage: ${DISK_USAGE}%" >> "$LOG_FILE"
    fi

    sleep 30
done
