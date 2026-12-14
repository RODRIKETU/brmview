# Branded BRM View console. The CortenDesk 1.24.0 entrypoint, nginx,
# supervisord, /data and /data/rustdesk are unchanged.
FROM ghcr.io/marcpope/cortendesk:1.24.0

ENV APP_NAME="BRM View" \
    APP_LOCALE="pt_BR" \
    CORTENDESK_CLIENT_URL_SCHEME="rustdesk"

RUN apk add --no-cache --virtual .brand-build python3 py3-pillow \
    && python3 -c "import PIL"

COPY res/brm/logo-brm.png res/brm/logo-brm-light.png /tmp/brand/
COPY flutter/assets/icon.png /tmp/brand/icon.png
COPY server/brand.py /tmp/brand/brand.py
COPY server/pages/ /tmp/brand/pages/
COPY server/login-bg.svg /app/public/assets/images/brm-login-bg.svg

# Optional /login installer URLs. Empty keeps the constant in server/brand.py.
# BRM_DOWNLOAD_IOS empty keeps the "Em breve · TestFlight" pill.
ARG BRM_DOWNLOAD_WINDOWS_X64=
ARG BRM_DOWNLOAD_WINDOWS_ARM64=
ARG BRM_DOWNLOAD_MACOS_ARM64=
ARG BRM_DOWNLOAD_MACOS_X64=
ARG BRM_DOWNLOAD_LINUX_DEB=
ARG BRM_DOWNLOAD_ANDROID=
ARG BRM_DOWNLOAD_DESKTOP_ALL=
ARG BRM_DOWNLOAD_IOS=

# Paths below are /app inside ghcr.io/marcpope/cortendesk:1.24.0 (tag v1.24.0).
# brand.py exits non-zero when one of them is missing or no longer matches.
RUN export BRM_DOWNLOAD_WINDOWS_X64="${BRM_DOWNLOAD_WINDOWS_X64}" \
        BRM_DOWNLOAD_WINDOWS_ARM64="${BRM_DOWNLOAD_WINDOWS_ARM64}" \
        BRM_DOWNLOAD_MACOS_ARM64="${BRM_DOWNLOAD_MACOS_ARM64}" \
        BRM_DOWNLOAD_MACOS_X64="${BRM_DOWNLOAD_MACOS_X64}" \
        BRM_DOWNLOAD_LINUX_DEB="${BRM_DOWNLOAD_LINUX_DEB}" \
        BRM_DOWNLOAD_ANDROID="${BRM_DOWNLOAD_ANDROID}" \
        BRM_DOWNLOAD_DESKTOP_ALL="${BRM_DOWNLOAD_DESKTOP_ALL}" \
        BRM_DOWNLOAD_IOS="${BRM_DOWNLOAD_IOS}" \
    && python3 /tmp/brand/brand.py \
    && APP_KEY="base64:$(php -r 'echo base64_encode(random_bytes(32));')" \
       php artisan view:clear --no-interaction \
    && rm -rf /tmp/brand \
    && apk del .brand-build
