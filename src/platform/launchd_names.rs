/// LaunchAgent and LaunchDaemon identifiers for the macOS service.
///
/// Installed jobs use `{org}.{app}_server` and `{org}.{app}_service`.
/// Privileged scripts are stored with the upstream template
/// `com.carriez.RustDesk` and rewritten before they run.
/// `com.carriez.{app}` is only the label written by the first rebranded builds.

pub const TEMPLATE_LAUNCHD_PREFIX: &str = "com.carriez.RustDesk";
pub const TEMPLATE_BUNDLE_ID: &str = "com.carriez.rustdesk";
pub const LEGACY_LAUNCHD_ORG: &str = "com.carriez";

pub fn agent_label(full_name: &str) -> String {
    format!("{full_name}_server")
}

pub fn daemon_label(full_name: &str) -> String {
    format!("{full_name}_service")
}

pub fn legacy_agent_label(app_name: &str) -> String {
    format!("{LEGACY_LAUNCHD_ORG}.{app_name}_server")
}

pub fn legacy_daemon_label(app_name: &str) -> String {
    format!("{LEGACY_LAUNCHD_ORG}.{app_name}_service")
}

pub fn agent_plist_path(label: &str) -> String {
    format!("/Library/LaunchAgents/{label}.plist")
}

pub fn daemon_plist_path(label: &str) -> String {
    format!("/Library/LaunchDaemons/{label}.plist")
}

/// Rewrite a privileged script or plist template for the installed client.
///
/// `com.carriez.RustDesk` is replaced before the generic `RustDesk` replacement
/// so the launchd label and the Preferences directory follow `org.app`.
/// A literal `com.carriez.{AppName}` left for cleanup of the previous label is
/// unchanged, because it does not contain the template token.
pub fn rewrite_privilege_template(
    input: &str,
    bundle_id: Option<&str>,
    app_name: &str,
    full_name: &str,
) -> String {
    let mut rewritten = input.replace(TEMPLATE_LAUNCHD_PREFIX, full_name);
    if let Some(bundle_id) = bundle_id {
        rewritten = rewritten.replace(TEMPLATE_BUNDLE_ID, bundle_id);
    }
    const SCHEME: &str = "\u{1}scheme\u{1}";
    rewritten = rewritten.replace("rustdesk://", SCHEME);
    rewritten = rewritten.replace("rustdesk", &app_name.to_lowercase());
    rewritten = rewritten.replace("RustDesk", app_name);
    rewritten.replace(SCHEME, "rustdesk://")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rewrites_launchd_template_to_org_and_app() {
        let input = "\
/Library/LaunchDaemons/com.carriez.RustDesk_service.plist
/Library/LaunchAgents/com.carriez.RustDesk_server.plist
/var/root/Library/Preferences/com.carriez.RustDesk/RustDesk.toml
com.carriez.rustdesk
rustdesk://id
/Applications/RustDesk.app
";
        let rewritten = rewrite_privilege_template(
            input,
            Some("com.digmidia.brmview.desktop"),
            "BRMView",
            "br.com.brmbrasil.BRMView",
        );
        assert!(rewritten.contains("/Library/LaunchDaemons/br.com.brmbrasil.BRMView_service.plist"));
        assert!(rewritten.contains("/Library/LaunchAgents/br.com.brmbrasil.BRMView_server.plist"));
        assert!(rewritten
            .contains("/var/root/Library/Preferences/br.com.brmbrasil.BRMView/BRMView.toml"));
        assert!(rewritten.contains("com.digmidia.brmview.desktop"));
        assert!(rewritten.contains("rustdesk://id"));
        assert!(rewritten.contains("/Applications/BRMView.app"));
        assert!(!rewritten.contains("com.carriez.RustDesk"));
        assert!(!rewritten.contains("com.carriez.rustdesk"));
        assert!(!rewritten.contains("/Applications/brmview.app"));
    }

    #[test]
    fn leaves_previous_brmview_launchd_names_for_cleanup() {
        let input = "\
/Library/LaunchAgents/com.carriez.BRMView_server.plist
/Library/LaunchDaemons/com.carriez.BRMView_service.plist
";
        let rewritten = rewrite_privilege_template(
            input,
            Some("com.digmidia.brmview.desktop"),
            "BRMView",
            "br.com.brmbrasil.BRMView",
        );
        assert_eq!(rewritten, input);
        assert_eq!(legacy_agent_label("BRMView"), "com.carriez.BRMView_server");
        assert_eq!(
            legacy_daemon_label("BRMView"),
            "com.carriez.BRMView_service"
        );
    }
}
