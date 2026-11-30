-- Serviços oficiais do Instituto Lírios (lista da Dra. Katlhen Carvalho).
-- Use em um banco que já existe (por exemplo, o da nuvem). Não apaga nada e pode ser rodado de novo.
--  * os serviços antigos são RENOMEADOS (as clientes, contratos e atendimentos ligados a eles continuam valendo);
--  * os que faltam são criados;
--  * nome, descrição, duração (minutos) e valor são atualizados.
-- Duração: onde a Dra. informou uma faixa (ex.: 45 a 60 min), vale o maior tempo, para a agenda não sobrepor horários.
-- Valor 0,00 = "consultar tabela de perfuração". Acompanhamento no parto e consultoria de amamentação não têm
-- duração de consulta definida; a agenda reserva 60 min.

USE instituto_lirios;

UPDATE servicos SET nome = 'Consulta de pré-natal de baixo risco' WHERE nome = 'Pré-natal';
UPDATE servicos SET nome = 'Taping pós-parto' WHERE nome = 'Puericultura';
UPDATE servicos SET nome = 'Consultoria de amamentação' WHERE nome = 'Consultoria de Amamentação';
UPDATE servicos SET nome = 'Perfuração auricular adulta' WHERE nome = 'Perfuração Humanizada';

INSERT INTO servicos (nome, descricao, duracao_min, valor) VALUES
  ('Consulta de pré-natal de baixo risco', 'Acompanhamento de gestantes de baixo risco: histórico, evolução da gravidez, exames e orientações. Duração de 45 a 60 minutos.', 60, 250.00),
  ('Taping pós-parto', 'Bandagens elásticas no pós-parto para conforto abdominal e suporte dos tecidos. Duração de 45 a 60 minutos, mais a retirada.', 60, 450.00),
  ('Consultoria de amamentação', 'Atendimento individualizado para iniciar ou melhorar a amamentação, com acompanhamento de até 15 ou 30 dias.', 60, 450.00),
  ('Auriculoterapia', 'Estímulo de pontos da orelha como prática complementar para estresse, ansiedade, tensão e sono. Duração de 30 a 45 minutos.', 45, 120.00),
  ('Perfuração auricular adulta', 'Perfuração auricular adulta com técnica humanizada e biossegurança. Valor conforme a tabela de perfuração. Duração de 30 a 45 minutos.', 45, 0.00),
  ('Acompanhamento no parto', 'Suporte contínuo, físico e emocional durante o trabalho de parto e o nascimento, conforme o plano contratado. Duração conforme o trabalho de parto.', 60, 1500.00),
  ('Laserterapia', 'Fotobiomodulação para cicatrização, desconfortos mamilares, dor e recuperação de tecidos. Valor por sessão. Duração de 30 a 60 minutos.', 60, 180.00),
  ('Aplicação de medicação', 'Administração de medicamentos por profissional de enfermagem, com prescrição válida quando necessária. A partir de R$ 100,00. Duração de 30 a 45 minutos.', 45, 100.00),
  ('Perfuração auricular infantil', 'Perfuração auricular infantil com acolhimento e atenção à segurança da criança. Valor conforme a tabela de perfuração. Duração de 30 a 45 minutos.', 45, 0.00)
ON DUPLICATE KEY UPDATE
  descricao   = VALUES(descricao),
  duracao_min = VALUES(duracao_min),
  valor       = VALUES(valor),
  ativo       = 1;

SELECT id, nome, duracao_min, valor, ativo FROM servicos ORDER BY nome;
