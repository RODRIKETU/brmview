Name:       rustdesk
Version:    1.5.6
Release:    0
Summary:    RPM package
License:    GPL-3.0
URL:        https://rustdesk.com
Vendor:     rustdesk <info@rustdesk.com>
Requires:   gtk3 libxcb libXfixes alsa-lib libva2 gstreamer1-plugins-base
Recommends: libayatana-appindicator-gtk3 libxdo

# https://docs.fedoraproject.org/en-US/packaging-guidelines/Scriptlets/

%description
The best open-source remote desktop client software, written in Rust.

%prep
# we have no source, so nothing here

%build
# we have no source, so nothing here

%global __python %{__python3}

%install
mkdir -p %{buildroot}/usr/bin/
mkdir -p %{buildroot}/usr/share/brmview/
mkdir -p %{buildroot}/usr/share/brmview/files/
mkdir -p %{buildroot}/usr/share/icons/hicolor/256x256/apps/
mkdir -p %{buildroot}/usr/share/icons/hicolor/scalable/apps/
install -m 755 $HBB/target/release/rustdesk %{buildroot}/usr/bin/brmview
install $HBB/libsciter-gtk.so %{buildroot}/usr/share/brmview/libsciter-gtk.so
install $HBB/res/rustdesk.service %{buildroot}/usr/share/brmview/files/brmview.service
install $HBB/res/128x128@2x.png %{buildroot}/usr/share/icons/hicolor/256x256/apps/brmview.png
install $HBB/res/scalable.svg %{buildroot}/usr/share/icons/hicolor/scalable/apps/brmview.svg
install $HBB/res/rustdesk.desktop %{buildroot}/usr/share/brmview/files/brmview.desktop
install $HBB/res/rustdesk-link.desktop %{buildroot}/usr/share/brmview/files/brmview-link.desktop

%files
/usr/bin/brmview
/usr/share/brmview/libsciter-gtk.so
/usr/share/brmview/files/brmview.service
/usr/share/icons/hicolor/256x256/apps/brmview.png
/usr/share/icons/hicolor/scalable/apps/brmview.svg
/usr/share/brmview/files/brmview.desktop
/usr/share/brmview/files/brmview-link.desktop
/usr/share/brmview/files/__pycache__/*

%changelog
# let's skip this for now

%pre
# can do something for centos7
case "$1" in
  1)
    # for install
  ;;
  2)
    # for upgrade
    systemctl stop brmview || true
  ;;
esac

%post
cp /usr/share/brmview/files/brmview.service /etc/systemd/system/brmview.service
cp /usr/share/brmview/files/brmview.desktop /usr/share/applications/
cp /usr/share/brmview/files/brmview-link.desktop /usr/share/applications/
systemctl daemon-reload
systemctl enable brmview
systemctl start brmview
update-desktop-database

%preun
case "$1" in
  0)
    # for uninstall
    systemctl stop brmview || true
    systemctl disable brmview || true
    rm /etc/systemd/system/brmview.service || true
  ;;
  1)
    # for upgrade
  ;;
esac

%postun
case "$1" in
  0)
    # for uninstall
    rm /usr/share/applications/brmview.desktop || true
    rm /usr/share/applications/brmview-link.desktop || true
    update-desktop-database
  ;;
  1)
    # for upgrade
  ;;
esac
