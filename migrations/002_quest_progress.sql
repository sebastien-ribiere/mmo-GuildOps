-- Migration additive (docs/18 formateur) : progression des quêtes à étapes, une ligne par
-- joueur et par quête ACCEPTÉE. « locked » / « available » se déduisent (pas de ligne).
-- players.quest reste la source de vérité de la quête d'accueil (contrat M1b inchangé).
-- Aucune donnée existante n'est modifiée ni supprimée.
CREATE TABLE IF NOT EXISTS quest_progress (
  player_id uuid NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  quest_id text NOT NULL CHECK (quest_id ~ '^[a-z0-9-]{1,64}$'),
  status text NOT NULL CHECK (status IN ('active','complete')),
  step integer NOT NULL CHECK (step >= 0),
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (player_id, quest_id)
);
