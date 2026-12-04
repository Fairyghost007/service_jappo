create schema if not exists jappo;

create table if not exists jappo.transactions (
    id_transaction text primary key,
    date_heure timestamp not null,
    type_operation text not null check (type_operation in ('envoi','paiement_marchand','retrait','depot')),
    montant_fcfa integer not null check (montant_fcfa between 1 and 5000000),
    solde_avant_fcfa integer not null check (solde_avant_fcfa between 0 and 50000000),
    anciennete_compte_jours integer not null check (anciennete_compte_jours between 0 and 50000),
    nb_operations_24h integer not null check (nb_operations_24h between 0 and 1000),
    nouveau_beneficiaire smallint not null check (nouveau_beneficiaire in (0,1)),
    nouvel_appareil smallint not null check (nouvel_appareil in (0,1)),
    fraude smallint check (fraude in (0,1))
);

create table if not exists jappo.evenements (
    id bigint generated always as identity primary key,
    cree_le timestamptz not null default clock_timestamp(),
    origine text not null check (origine in ('api','reference','incident','derive','reprise')),
    code_http integer not null check (code_http between 200 and 599),
    duree_ms double precision not null check (duree_ms >= 0),
    montant_fcfa integer,
    probabilite double precision check (probabilite between 0 and 1),
    decision text check (decision in ('accepter','bloquer')),
    version_modele text
);
create index if not exists evenements_origine_date on jappo.evenements (origine, cree_le);

create table if not exists jappo.alertes (
    origine text not null,
    indicateur text not null,
    active boolean not null,
    valeur double precision not null,
    mise_a_jour timestamptz not null default now(),
    primary key (origine, indicateur)
);
