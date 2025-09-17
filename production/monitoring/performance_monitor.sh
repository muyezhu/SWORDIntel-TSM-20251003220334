#!/bin/bash
# TSM Performance Monitor - MONITOR Agent
# 5-User Deployment Performance Tracking

LOG_FILE="production/logs/performance_monitor.log"
mkdir -p "$(dirname "$LOG_FILE")"

while true; do
    TIMESTAMP=$(date -Iseconds)

    # Authentication performance
    if [ -f "production/logs/auth_performance.log" ]; then
        AUTH_AVG_TIME=$(tail -n 10 "production/logs/auth_performance.log" | grep "auth_time" | awk '{sum+=$3} END {print sum/NR}' 2>/dev/null || echo "N/A")
    else
        AUTH_AVG_TIME="N/A"
    fi

    # Session management performance
    if [ -f "production/logs/session_performance.log" ]; then
        SESSION_AVG_TIME=$(tail -n 10 "production/logs/session_performance.log" | grep "session_time" | awk '{sum+=$3} END {print sum/NR}' 2>/dev/null || echo "N/A")
    else
        SESSION_AVG_TIME="N/A"
    fi

    # Search performance
    if [ -f "production/logs/search_performance.log" ]; then
        SEARCH_AVG_TIME=$(tail -n 10 "production/logs/search_performance.log" | grep "search_time" | awk '{sum+=$3} END {print sum/NR}' 2>/dev/null || echo "N/A")
    else
        SEARCH_AVG_TIME="N/A"
    fi

    # Log performance metrics
    echo "$TIMESTAMP | PERFORMANCE | Auth: ${AUTH_AVG_TIME}ms | Session: ${SESSION_AVG_TIME}ms | Search: ${SEARCH_AVG_TIME}ms" >> "$LOG_FILE"

    # Performance alerts
    if [ "$AUTH_AVG_TIME" != "N/A" ] && [ "$(echo "$AUTH_AVG_TIME > 3000" | bc 2>/dev/null || echo "0")" -eq "1" ]; then
        echo "$TIMESTAMP | ALERT | Authentication too slow: ${AUTH_AVG_TIME}ms > 3000ms" >> "$LOG_FILE"
    fi

    sleep 45
done
