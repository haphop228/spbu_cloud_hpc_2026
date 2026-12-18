FROM postgres:16-alpine
COPY init.sql /docker-entrypoint-initdb.d/
COPY pg_hba.conf /etc/postgresql/cloudcalc_hba.conf
CMD ["postgres", "-c", "hba_file=/etc/postgresql/cloudcalc_hba.conf"]
