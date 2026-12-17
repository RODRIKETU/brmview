on run {daemon_file, agent_file, user}

  set prefs_dir to "/Users/" & user & "/Library/Preferences/com.carriez.RustDesk/"
  set prefs_toml to quoted form of (prefs_dir & "RustDesk.toml")
  set prefs2_toml to quoted form of (prefs_dir & "RustDesk2.toml")
  set root_prefs to "/var/root/Library/Preferences/com.carriez.RustDesk/"

  -- Previous builds registered com.carriez.BRMView_* . correct_app_name() does not
  -- rewrite that literal, so this removes it without touching the new label.
  set sh_legacy to "launchctl bootout system/com.carriez.BRMView_service 2>/dev/null || launchctl unload -w /Library/LaunchDaemons/com.carriez.BRMView_service.plist 2>/dev/null || true; /bin/rm -f /Library/LaunchDaemons/com.carriez.BRMView_service.plist; legacy_uid=$(/usr/bin/id -u " & quoted form of user & " 2>/dev/null || true); if [ -n \"$legacy_uid\" ]; then launchctl bootout gui/$legacy_uid/com.carriez.BRMView_server 2>/dev/null || launchctl bootout user/$legacy_uid/com.carriez.BRMView_server 2>/dev/null || true; fi; launchctl unload -w /Library/LaunchAgents/com.carriez.BRMView_server.plist 2>/dev/null || true; /bin/rm -f /Library/LaunchAgents/com.carriez.BRMView_server.plist;"

  set sh1 to "echo " & quoted form of daemon_file & " > /Library/LaunchDaemons/com.carriez.RustDesk_service.plist && chown root:wheel /Library/LaunchDaemons/com.carriez.RustDesk_service.plist;"

  set sh2 to "echo " & quoted form of agent_file & " > /Library/LaunchAgents/com.carriez.RustDesk_server.plist && chown root:wheel /Library/LaunchAgents/com.carriez.RustDesk_server.plist;"

  set sh3 to "mkdir -p " & quoted form of root_prefs & " && cp -rf " & prefs_toml & " " & quoted form of root_prefs & ";"

  set sh4 to "cp -rf " & prefs2_toml & " " & quoted form of root_prefs & ";"

  set sh5 to "launchctl bootout system/com.carriez.RustDesk_service 2>/dev/null || launchctl unload -w /Library/LaunchDaemons/com.carriez.RustDesk_service.plist 2>/dev/null || true; launchctl bootstrap system /Library/LaunchDaemons/com.carriez.RustDesk_service.plist 2>/dev/null || launchctl load -w /Library/LaunchDaemons/com.carriez.RustDesk_service.plist;"

  set sh to sh_legacy & sh1 & sh2 & sh3 & sh4 & sh5

  do shell script sh with prompt "RustDesk wants to install daemon and agent" with administrator privileges
end run
