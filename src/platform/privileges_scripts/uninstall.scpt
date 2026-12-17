-- Missing jobs and plists are not an error. com.carriez.BRMView_* is the
-- label written before launchd names followed ORG.APP_NAME.
set sh1 to "launchctl bootout system/com.carriez.RustDesk_service 2>/dev/null || launchctl unload -w /Library/LaunchDaemons/com.carriez.RustDesk_service.plist 2>/dev/null || true;"
set sh2 to "console_uid=$(/usr/bin/stat -f %u /dev/console 2>/dev/null || true); if [ -n \"$console_uid\" ] && [ \"$console_uid\" != \"0\" ]; then launchctl bootout gui/$console_uid/com.carriez.RustDesk_server 2>/dev/null || launchctl bootout user/$console_uid/com.carriez.RustDesk_server 2>/dev/null || true; launchctl bootout gui/$console_uid/com.carriez.BRMView_server 2>/dev/null || launchctl bootout user/$console_uid/com.carriez.BRMView_server 2>/dev/null || true; fi; launchctl unload -w /Library/LaunchAgents/com.carriez.RustDesk_server.plist 2>/dev/null || true; launchctl unload -w /Library/LaunchAgents/com.carriez.BRMView_server.plist 2>/dev/null || true;"
set sh3 to "launchctl bootout system/com.carriez.BRMView_service 2>/dev/null || launchctl unload -w /Library/LaunchDaemons/com.carriez.BRMView_service.plist 2>/dev/null || true;"
set sh4 to "/bin/rm -f /Library/LaunchDaemons/com.carriez.RustDesk_service.plist /Library/LaunchAgents/com.carriez.RustDesk_server.plist /Library/LaunchDaemons/com.carriez.BRMView_service.plist /Library/LaunchAgents/com.carriez.BRMView_server.plist;"

set sh to sh1 & sh2 & sh3 & sh4
do shell script sh with prompt "RustDesk wants to unload daemon" with administrator privileges
