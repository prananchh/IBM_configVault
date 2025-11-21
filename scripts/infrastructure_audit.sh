#!/bin/bash
# Infrastructure Audit Script for InfraDeck
# Demonstrates Linux shell scripting and Unix tool integration

set -euo pipefail

# Configuration
CONFIG_DIRS=("/etc/nginx" "/etc/apache2" "/etc/postgresql" "/etc/mysql")
AUDIT_LOG="infrastructure_audit_$(date +%Y%m%d_%H%M%S).log"
OUTPUT_DIR="./audit_reports"

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$AUDIT_LOG"
}

log "=== Infrastructure Audit Started ==="
log "Scanning configuration directories: ${CONFIG_DIRS[*]}"

# Function to scan directory for configuration files
scan_config_dir() {
    local dir=$1
    
    if [ ! -d "$dir" ]; then
        log "WARNING: Directory does not exist: $dir"
        return 1
    fi
    
    log "Scanning: $dir"
    
    # Use find to locate configuration files (Linux sysadmin skill)
    find "$dir" -type f \( -name "*.conf" -o -name "*.cfg" -o -name "*.yml" -o -name "*.yaml" -o -name "*.ini" \) 2>/dev/null | while read -r file; do
        log "Found config file: $file"
        
        # Check file permissions using stat (Linux security auditing)
        perms=$(stat -c "%a" "$file" 2>/dev/null || stat -f "%A" "$file" 2>/dev/null || echo "unknown")
        owner=$(stat -c "%U:%G" "$file" 2>/dev/null || stat -f "%Su:%Sg" "$file" 2>/dev/null || echo "unknown")
        size=$(stat -c "%s" "$file" 2>/dev/null || stat -f "%z" "$file" 2>/dev/null || echo "unknown")
        
        log "  Permissions: $perms | Owner: $owner | Size: $size bytes"
        
        # Check for common security issues using grep (Linux text processing)
        if grep -qiE "password|secret|key|token" "$file" 2>/dev/null; then
            log "  WARNING: Potential security-sensitive content found"
            grep -nE "password|secret|key|token" "$file" 2>/dev/null | head -5 >> "${OUTPUT_DIR}/security_warnings.txt" || true
        fi
        
        # Check for syntax errors (demonstrates Linux service management knowledge)
        if [[ "$file" == *.conf ]] && command -v nginx &> /dev/null; then
            if nginx -t -c "$file" 2>&1 | grep -q "syntax is ok"; then
                log "  OK: nginx config syntax valid"
            fi
        fi
    done
    
    return 0
}

# Scan each configuration directory
for dir in "${CONFIG_DIRS[@]}"; do
    scan_config_dir "$dir"
done

# Use infradeck CLI to index found configurations (demonstrates CLI integration)
log "Indexing configurations with InfraDeck CLI..."
for dir in "${CONFIG_DIRS[@]}"; do
    if [ -d "$dir" ]; then
        infradeck scan "$dir" --recursive >> "$AUDIT_LOG" 2>&1 || log "Warning: Scan failed for $dir"
        infradeck index "$dir" --recursive >> "$AUDIT_LOG" 2>&1 || log "Warning: Index failed for $dir"
    fi
done

# Generate compliance report using awk (Linux data processing)
log "Generating compliance report..."
infradeck compliance > "${OUTPUT_DIR}/compliance_report.txt" 2>&1 || log "Warning: Compliance check failed"

# Count configurations using Unix tools (demonstrates Linux skills)
TOTAL_CONFIGS=$(infradeck list 2>/dev/null | grep -c "Environment:" || echo "0")
log "Total environments found: $TOTAL_CONFIGS"

# Use awk to extract statistics (Linux text processing)
infradeck list 2>/dev/null | awk '
    /Environment:/ { env++ }
    /Services:/ { split($0, a, ":"); services += a[2] }
    /Configurations:/ { split($0, a, ":"); configs += a[2] }
    END {
        print "Statistics:"
        print "  Environments: " env
        print "  Total Services: " services
        print "  Total Configurations: " configs
    }
' > "${OUTPUT_DIR}/statistics.txt"

log "=== Infrastructure Audit Completed ==="
log "Reports saved to: $OUTPUT_DIR"
log "Audit log: $AUDIT_LOG"

# Display summary using tail (Linux log monitoring)
log "=== Audit Summary ==="
tail -n 20 "$AUDIT_LOG"

exit 0

