FROM mysql:8.4

COPY docker/mysql/conf.d/my.cnf /etc/mysql/conf.d/my.cnf
COPY docker/mysql/init/01-init.sql /docker-entrypoint-initdb.d/01-init.sql
