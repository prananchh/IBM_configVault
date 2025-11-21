#!/bin/bash
# Configuration Change Monitor for InfraDeck
# Demonstrates Linux system monitoring and log watching

set -euo pipefail

# Configuration
MONITOR_DIRS=("/etc/nginx" "/etc/apache2")
CHECK_INTERVAL=60  # seconds
LOG_FILE="config_monitor_$(date +%Y%m%d).log"
STATE_FILE=".config_state"

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Function to get file hash (demonstrates Linux file integrity checking)
get_file_hash() {
    local file=$1
    # Use md5sum (Linux file integrity tool)
    if command -v md5sum &> /dev/null; then
        md5sum "$file" | awk '{print $1}'
    elif command -v md5 &> /dev/null; then
        md5 -q "$file"
    else
        stat -c "%Y:%s" "$file" 2>/dev/null || stat -f "%m:%z" "$file"
    fi
}

# Function to check for changes
check_config_changes() {
    local dir=$1
    
    # Use find to locate configuration files (Linux file system navigation)
    find "$dir" -type f \( -name "*.conf" -o -name "*.cfg" -o -name "*.yml" \) 2>/dev/null | while read -r file; do
        current_hash=$(get_file_hash "$file")
        stored_hash=$(grep "^$file:" "$STATE_FILE" 2>/dev/null | cut -d: -f2)
        
        if [ -z "$stored_hash" ]; then
            # New file
            echo "$file:$current_hash" >> "$STATE_FILE"
            log "NEW: $file (initialized)"
        elif [ "$stored_hash" != "$current_hash" ]; then
            # File changed
            log "CHANGED: $file"
            
            # Use diff to show what changed (Linux text comparison)
            if [ -f "$file" ]; then
                old_file="${file}.old"
                if [ -f "$old_file" ]; then
                    log "Diff for $file:"
                    diff -u "$old_file" "$file" | head -20 | tee -a "$LOG_FILE" || true
                fi
            fi
            
            # Update state
            sed -i.bak "s|^$file:.*|$file:$current_hash|" "$STATE_FILE" 2>/dev/null || \
                sed -i '' "s|^$file:.*|$file:$current_hash|" "$STATE_FILE" 2>/dev/null
            
            # Notify InfraDeck CLI (demonstrates automation)
            log "Re-indexing changed file: $file"
            infradeck index "$(dirname "$file")" 2>&1 | head -5 | tee -a "$LOG_FILE" || true
        fi
    done
}

# Function to backup configuration before change
backup_config() {
    local file=$1
    local backup="${file}.old"
    cp "$file" "$backup" 2>/dev/null || log "Warning: Could not backup $file"
}

# Initialize state file
touch "$STATE_FILE"

log "=== Configuration Monitor Started ==="
log "Monitoring directories: ${MONITOR_DIRS[*]}"
log "Check interval: ${CHECK_INTERVAL} seconds"
log "Log file: $LOG_FILE"

# Initial scan
for dir in "${MONITOR_DIRS[@]}"; do
    if [ -d "$dir" ]; then
        log "Initial scan of: $dir"
        find "$dir" -type f \( -name "*.conf" -o -name "*.cfg" \) 2>/dev/null | while read -r file; do
            echo "$file:$(get_file_hash "$file")" >> "$STATE_FILE"
        done
    fi
done

# Main monitoring loop (demonstrates Linux daemon-like behavior)
log "Starting monitoring loop..."
while true; do
    for dir in "${MONITOR_DIRS[@]}"; do
        if [ -d "$dir" ]; then
            check_config_changes "$dir"
        fi
    done
    
    # Wait for next check
    sleep "$CHECK_INTERVAL"
done

