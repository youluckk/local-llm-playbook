# nginx officiel, version stable minimale, figée par empreinte. Dependabot propose les mises à jour.
FROM nginx:stable-alpine-slim@sha256:2192246648c6f5e77d39051cc572201eca0eb006a4bad0347eeab4768415b682
ARG DOMAINE
COPY nginx.conf /etc/nginx/nginx.conf
RUN test -n "$DOMAINE" && sed -i "s/server_name DOMAINE;/server_name $DOMAINE;/" /etc/nginx/nginx.conf && rm -rf /etc/nginx/conf.d /usr/share/nginx/html
COPY site /site
USER 101:101
ENTRYPOINT ["nginx"]
CMD ["-g", "daemon off;"]
