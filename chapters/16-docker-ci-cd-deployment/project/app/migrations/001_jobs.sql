CREATE TABLE jobs (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    text        text NOT NULL,
    status      text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'running', 'done', 'dead')),
    results     jsonb NOT NULL DEFAULT '{}',   -- step name -> result
    attempts    int NOT NULL DEFAULT 0,
    lease_until timestamptz,
    worker      text
);
CREATE INDEX jobs_open ON jobs (id) WHERE status IN ('queued', 'running');
