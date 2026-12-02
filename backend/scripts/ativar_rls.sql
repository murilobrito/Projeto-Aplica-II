-- Tranca a API automática do Supabase (PostgREST) para as tabelas do projeto.
-- A nossa API conecta como dono das tabelas e não é afetada pelo RLS; quem chegar
-- pela API pública do Supabase com a chave anon passa a não ver nem gravar nada.
--
-- Rode no SQL Editor do Supabase e, em seguida, teste um login no site. Para desfazer:
-- troque ENABLE por DISABLE nas linhas abaixo.

ALTER TABLE public.cooperativa  ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.usuario      ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.dispositivo  ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.coleta       ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.correcao     ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.categoria    ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.grupo        ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.item         ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.precobase    ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ajusteitem   ENABLE ROW LEVEL SECURITY;
