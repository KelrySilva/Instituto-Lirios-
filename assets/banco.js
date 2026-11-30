/* ============================================================================
   INSTITUTO LÍRIOS — camada de dados
   assets/banco.js
   ----------------------------------------------------------------------------
   Uma única interface (Banco) com dois backends:

     modo "api"    -> conversa com a API em server/ (Node + Express + MySQL)
     modo "local"  -> usa localStorage (funciona mesmo sem o servidor)

   Na abertura da página, Banco.carregar() testa /api/health. Se a API
   responder, os dados vêm do MySQL; se não, tudo continua funcionando
   com os dados locais. Assim a demonstração nunca quebra.

   Leituras são síncronas (o cache é preenchido no carregar), para não obrigar
   await em cada render. Escritas são assíncronas e atualizam o cache.
   ============================================================================ */
(function (global) {
  'use strict';

  // Endereço da API: na nuvem, as telas e a API ficam no mesmo endereço; no computador, a API é a porta 3000.
  function enderecoDaApi() {
    var l = global.location;
    if (l && /^https?:$/.test(l.protocol)) {
      var local = /^(localhost|127\.0\.0\.1)$/.test(l.hostname);
      if (!local) return l.origin + '/api';
      if (l.port === '3000') return '/api';
    }
    return 'http://localhost:3000/api';
  }
  var API_PADRAO = enderecoDaApi();

  var CHAVE = {
    clientes: 'lirios:clientes:v2',
    atendimentos: 'lirios:atendimentos:v2',
    exames: 'lirios:exames:v2',
    contratos: 'lirios:contratos:v2',
    agenda: 'lirios:agenda:v2',
    pendencias: 'lirios:pendencias:v2',
    servicos: 'lirios:servicos:v2',
    sequencia: 'lirios:sequencia:v2',
    documentos: 'lirios:documentos:v2'
  };

  var ROTULOS = {
    parto: { normal: 'Normal', cesarea: 'Cesárea', a_definir: 'A definir' },
    sexo: { feminino: 'Feminino', masculino: 'Masculino', nao_informado: 'Ainda não sabe' },
    mov: { ativas: 'Ativas', pouco_ativas: 'Pouco ativas', ainda_nao_sente: 'Ainda não sente' },
    status: { ativa: 'Ativa', pendente: 'Pendente', inativa: 'Inativa' }
  };

  /* ------------------------------ utilidades ------------------------------ */

  function pad(n) { return String(n).padStart(2, '0'); }

  function hojeISO() {
    var d = new Date();
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  }

  function somarDias(iso, dias) {
    var d = new Date(iso + 'T00:00:00Z');
    d.setUTCDate(d.getUTCDate() + dias);
    return d.toISOString().slice(0, 10);
  }

  function normalizar(texto) {
    return String(texto == null ? '' : texto).trim().toLowerCase();
  }

  function inverter(mapa) {
    return Object.keys(mapa).reduce(function (acc, chave) {
      acc[mapa[chave]] = chave;
      return acc;
    }, {});
  }

  var PART0_INV = inverter(ROTULOS.parto);
  var SEXO_INV = inverter(ROTULOS.sexo);
  var MOV_INV = inverter(ROTULOS.mov);

  /** 'DD/MM/AAAA' ou 'AAAA-MM-DD' -> 'AAAA-MM-DD' */
  function paraISO(valor) {
    var texto = String(valor == null ? '' : valor).trim();
    if (/^\d{4}-\d{2}-\d{2}$/.test(texto)) return texto;
    var br = texto.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
    return br ? br[3] + '-' + br[2] + '-' + br[1] : '';
  }

  function lerLocal(chave) {
    try {
      var bruto = global.localStorage.getItem(chave);
      return bruto ? JSON.parse(bruto) : null;
    } catch (erro) {
      console.warn('[Banco] falha ao ler ' + chave, erro);
      return null;
    }
  }

  function gravarLocal(chave, valor) {
    try {
      global.localStorage.setItem(chave, JSON.stringify(valor));
      return true;
    } catch (erro) {
      console.warn('[Banco] falha ao gravar ' + chave, erro);
      return false;
    }
  }

  /**
   * Próximo id do modo local. Considera o maior id já existente em todas as
   * coleções — senão o primeiro registro criado repetiria o id 1 dos dados
   * iniciais e as buscas por id passariam a devolver o registro errado.
   */
  function proximoId() {
    var maior = Number(lerLocal(CHAVE.sequencia) || 0);

    ['clientes', 'atendimentos', 'contratos', 'agenda', 'pendencias', 'servicos'].forEach(function (colecao) {
      (Banco[colecao] || []).forEach(function (item) {
        if (Number(item.id) > maior) maior = Number(item.id);
      });
    });

    var novo = maior + 1;
    gravarLocal(CHAVE.sequencia, novo);
    return novo;
  }

  /* --------------------------------- seeds -------------------------------- */

  function gestacaoSeed() {
    var dum = somarDias(hojeISO(), -259);
    return {
      id: 1,
      dum: dum,
      dpp: somarDias(dum, 280),
      parto: 'Normal',
      bebe: 'Helena',
      sexo: 'Feminino',
      mov: 'Ativas',
      obs: 'Cliente relata desconforto lombar leve. Acompanhamento dentro do esperado.'
    };
  }

  function servicosSeed() {
    return [
      { id: 1, nome: 'Consulta de pré-natal de baixo risco', descricao: 'Acompanhamento de gestantes de baixo risco: histórico, evolução da gravidez, exames e orientações. Duração de 45 a 60 minutos.', duracao_min: 60, valor: 250, ativo: 1 },
      { id: 2, nome: 'Taping pós-parto', descricao: 'Bandagens elásticas no pós-parto para conforto abdominal e suporte dos tecidos. Duração de 45 a 60 minutos, mais a retirada.', duracao_min: 60, valor: 450, ativo: 1 },
      { id: 3, nome: 'Consultoria de amamentação', descricao: 'Atendimento individualizado para iniciar ou melhorar a amamentação, com acompanhamento de até 15 ou 30 dias.', duracao_min: 60, valor: 450, ativo: 1 },
      { id: 4, nome: 'Auriculoterapia', descricao: 'Estímulo de pontos da orelha como prática complementar para estresse, ansiedade, tensão e sono. Duração de 30 a 45 minutos.', duracao_min: 45, valor: 120, ativo: 1 },
      { id: 5, nome: 'Perfuração auricular adulta', descricao: 'Perfuração auricular adulta com técnica humanizada e biossegurança. Valor conforme a tabela de perfuração. Duração de 30 a 45 minutos.', duracao_min: 45, valor: 0, ativo: 1 },
      { id: 6, nome: 'Acompanhamento no parto', descricao: 'Suporte contínuo, físico e emocional durante o trabalho de parto e o nascimento, conforme o plano contratado. Duração conforme o trabalho de parto.', duracao_min: 60, valor: 1500, ativo: 1 },
      { id: 7, nome: 'Laserterapia', descricao: 'Fotobiomodulação para cicatrização, desconfortos mamilares, dor e recuperação de tecidos. Valor por sessão. Duração de 30 a 60 minutos.', duracao_min: 60, valor: 180, ativo: 1 },
      { id: 8, nome: 'Aplicação de medicação', descricao: 'Administração de medicamentos por profissional de enfermagem, com prescrição válida quando necessária. A partir de R$ 100,00. Duração de 30 a 45 minutos.', duracao_min: 45, valor: 100, ativo: 1 },
      { id: 9, nome: 'Perfuração auricular infantil', descricao: 'Perfuração auricular infantil com acolhimento e atenção à segurança da criança. Valor conforme a tabela de perfuração. Duração de 30 a 45 minutos.', duracao_min: 45, valor: 0, ativo: 1 }
    ];
  }

  function clientesSeed() {
    var base = [
      ['Maria Silva', '000.000.000-00', '1995-05-15', '(99) 99999-0001', 'maria@email.com', 1, 'Ativa'],
      ['Ana Sousa', '', '1998-03-22', '(99) 99999-0002', 'ana@email.com', 2, 'Ativa'],
      ['Carla Lima', '', '1992-11-07', '(99) 99999-0003', 'carla@email.com', 3, 'Ativa'],
      ['Júlia Alves', '', '2001-06-14', '(99) 99999-0004', 'julia@email.com', 4, 'Ativa'],
      ['Fernanda Rocha', '', '1996-09-30', '(99) 99999-0005', 'fernanda@email.com', 5, 'Ativa'],
      ['Mariana Costa', '', '1999-01-18', '(99) 99999-0006', 'mariana@email.com', 1, 'Ativa'],
      ['Carla Rocha', '', '1994-07-02', '(99) 99999-0007', 'carla.rocha@email.com', 1, 'Pendente']
    ];

    return base.map(function (linha, indice) {
      return {
        id: indice + 1,
        nome: linha[0],
        cpf: linha[1],
        nascimento: linha[2],
        telefone: linha[3],
        email: linha[4],
        cidade: 'Balsas - MA',
        servico_principal_id: linha[5],
        servico: servicosSeed()[linha[5] - 1].nome,
        status: linha[6],
        gestacao: linha[0] === 'Maria Silva' ? gestacaoSeed() : null
      };
    });
  }

  function atendimentosSeed() {
    var base = [
      { dias: -17, servico: 'Consulta de pré-natal de baixo risco', exames: ['Hemograma completo'], anotacoes: 'Consulta de rotina. Gestação evoluindo sem intercorrências.' },
      { dias: -31, servico: 'Consultoria de amamentação', exames: [], anotacoes: 'Orientações sobre pega e posicionamento.' },
      { dias: -45, servico: 'Consulta de pré-natal de baixo risco', exames: ['Ultrassom obstétrico'], anotacoes: 'Avaliação inicial do pré-natal.' }
    ];

    return base.map(function (item, indice) {
      return {
        id: indice + 1,
        cliente_id: 1,
        cliente: 'Maria Silva',
        servico: item.servico,
        data: somarDias(hojeISO(), item.dias),
        profissional: 'Dra. Katlhen Carvalho',
        anotacoes: item.anotacoes,
        bpm: '145',
        movimentacoes: 'Ativas',
        exames: item.exames,
        emocional: 'Tranquila com o acompanhamento.'
      };
    });
  }

  function contratosSeed() {
    var base = [
      ['Maria Silva', 1, 'Consulta de pré-natal de baixo risco', 'Assinado', 250],
      ['Ana Sousa', 2, 'Taping pós-parto', 'Pendente', 450],
      ['Carla Lima', 3, 'Consultoria de amamentação', 'Assinado', 450],
      ['Júlia Alves', 4, 'Auriculoterapia', 'Pendente', 120],
      ['Fernanda Rocha', 1, 'Consulta de pré-natal de baixo risco', 'Assinado', 250]
    ];

    return base.map(function (linha, indice) {
      return {
        id: indice + 1,
        cliente_id: indice + 1,
        cliente: linha[0],
        servico_id: linha[1],
        servico: linha[2],
        status: linha[3],
        assinado: linha[3] === 'Assinado',
        valor: linha[4]
      };
    });
  }

  function agendaSeed() {
    var base = [
      { dias: 0, hora: '09:30', cliente: 'Maria Silva', servico: 'Consulta de pré-natal de baixo risco', duracao: 60 },
      { dias: 1, hora: '08:30', cliente: 'Fernanda Rocha', servico: 'Perfuração auricular adulta', duracao: 45 },
      { dias: 1, hora: '10:00', cliente: 'Ana Sousa', servico: 'Taping pós-parto', duracao: 60 },
      { dias: 4, hora: '10:30', cliente: 'Ana Sousa', servico: 'Taping pós-parto', duracao: 60 },
      { dias: 9, hora: '14:00', cliente: 'Carla Lima', servico: 'Consultoria de amamentação', duracao: 60 },
      { dias: 16, hora: '16:00', cliente: 'Júlia Alves', servico: 'Auriculoterapia', duracao: 45 }
    ];

    return base.map(function (item, indice) {
      return {
        id: indice + 1,
        cliente: item.cliente,
        servico: item.servico,
        inicio: somarDias(hojeISO(), item.dias) + ' ' + item.hora + ':00',
        duracao_min: item.duracao,
        status: 'agendado',
        observacao: ''
      };
    });
  }

  function pendenciasSeed() {
    var base = [
      ['Maria Silva', 1, 'contrato', 'Contrato aguardando assinatura'],
      ['Ana Sousa', 2, 'exame', 'Exame pendente'],
      ['Carla Lima', 3, 'confirmacao', 'Confirmar consulta'],
      ['Júlia Alves', 4, 'anotacao', 'Anotação do atendimento']
    ];

    return base.map(function (linha, indice) {
      return {
        id: indice + 1,
        cliente_id: linha[1],
        cliente: linha[0],
        tipo: linha[2],
        descricao: linha[3],
        status: 'aberta'
      };
    });
  }

  /* ------------------------------ normalização ---------------------------- */

  function clienteDaApi(bruto, gestacoes) {
    var gestacao = null;

    if (gestacoes && Array.isArray(gestacoes)) {
      var aberta = gestacoes.filter(function (g) {
        return Number(g.cliente_id) === Number(bruto.id) && !g.encerrada_em;
      })[0];

      if (aberta) {
        gestacao = {
          id: aberta.id,
          dum: aberta.dum,
          dpp: aberta.dpp,
          parto: ROTULOS.parto[aberta.tipo_parto] || 'A definir',
          bebe: aberta.bebe_nome || '',
          sexo: ROTULOS.sexo[aberta.bebe_sexo] || 'Ainda não sabe',
          mov: ROTULOS.mov[aberta.movimentacoes] || 'Ativas',
          obs: aberta.observacoes || ''
        };
      }
    }

    return {
      id: bruto.id,
      nome: bruto.nome,
      cpf: bruto.cpf || '',
      nascimento: paraISO(bruto.data_nascimento),
      telefone: bruto.telefone || '',
      email: bruto.email || '',
      cidade: bruto.cidade || '',
      servico_principal_id: bruto.servico_principal_id,
      servico: bruto.servico_principal || '',
      status: ROTULOS.status[String(bruto.status).toLowerCase()] || 'Ativa',
      criado_em: String(bruto.criado_em || '').slice(0, 10),
      gestacao: gestacao
    };
  }

  function atendimentoDaApi(bruto) {
    var exames = (bruto.exames || []).map(function (e) {
      return typeof e === 'string' ? e : e.nome;
    });

    return {
      id: bruto.id,
      cliente_id: bruto.cliente_id,
      cliente: bruto.cliente,
      servico: bruto.servico || '',
      data: bruto.data_atendimento,
      profissional: bruto.profissional || '',
      anotacoes: bruto.anotacoes || '',
      bpm: bruto.bpm || '',
      movimentacoes: bruto.movimentacoes || '',
      exames: exames,
      emocional: bruto.estado_emocional || ''
    };
  }

  function contratoDaApi(bruto) {
    return {
      id: bruto.id,
      cliente_id: bruto.cliente_id,
      cliente: bruto.cliente,
      servico_id: bruto.servico_id,
      servico: bruto.servico,
      status: bruto.status === 'assinado' ? 'Assinado' : (bruto.status === 'cancelado' ? 'Cancelado' : 'Pendente'),
      assinado: bruto.status === 'assinado',
      valor: bruto.valor
    };
  }

  function agendamentoDaApi(bruto) {
    return {
      id: bruto.id,
      cliente_id: bruto.cliente_id,
      cliente: bruto.cliente,
      servico: bruto.servico,
      servico_id: bruto.servico_id,
      inicio: String(bruto.inicio).slice(0, 19),
      duracao_min: bruto.duracao_min,
      status: bruto.status,
      observacao: bruto.observacao || ''
    };
  }

  /** Modo local: mesma regra da API (uma pendência de contrato aberta enquanto houver contrato pendente). */
  /** O registro é da cliente? Compara pelo id; só usa o nome quando o registro não tem id. */
  function registroDaCliente(registro, cliente) {
    if (registro.cliente_id != null && cliente.id != null) {
      return Number(registro.cliente_id) === Number(cliente.id);
    }
    return normalizar(registro.cliente) === normalizar(cliente.nome);
  }

  function sincronizarPendenciaContratoLocal(nomeCliente, idCliente) {
    function daCliente(item) {
      return registroDaCliente(item, { id: idCliente, nome: nomeCliente });
    }

    var pendentes = Banco.contratos.filter(function (c) {
      return daCliente(c) && !c.assinado && c.status === 'Pendente';
    }).length;
    var abertas = Banco.pendencias.filter(function (p) {
      return daCliente(p) && p.tipo === 'contrato' && p.status === 'aberta';
    });

    if (pendentes > 0 && !abertas.length) {
      Banco.pendencias.push({
        id: proximoId(), cliente_id: idCliente, cliente: nomeCliente,
        tipo: 'contrato', descricao: 'Contrato aguardando assinatura', status: 'aberta'
      });
    } else if (pendentes === 0) {
      abertas.forEach(function (p) { p.status = 'resolvida'; });
    }
    Banco.salvarLocal(CHAVE.pendencias, Banco.pendencias);
  }

  function pendenciaDaApi(bruto) {
    return {
      id: bruto.id,
      cliente_id: bruto.cliente_id,
      cliente: bruto.cliente,
      tipo: bruto.tipo,
      descricao: bruto.descricao,
      status: bruto.status
    };
  }

  function servicoDaApi(bruto) {
    return {
      id: bruto.id,
      nome: bruto.nome,
      descricao: bruto.descricao || '',
      duracao_min: bruto.duracao_min,
      valor: bruto.valor,
      ativo: bruto.ativo
    };
  }

  /* ---------------------------------- API --------------------------------- */

  var Banco = {
    modo: 'local',
    baseUrl: API_PADRAO,
    erro: null,

    clientes: [],
    atendimentos: [],
    exames: [],
    contratos: [],
    agenda: [],
    pendencias: [],
    servicos: [],
    dashboard: null,
    lembretes: [],
    lirioUrl: '',          // endereço do chat do Lírio (vem de LIRIO_URL no servidor)

    /* ------------------------------- carga -------------------------------- */

    /* ------------------------------ sessão -------------------------------- */

    token: function () {
      try { return global.localStorage.getItem('lirios.token') || ''; } catch (erro) { return ''; }
    },

    guardarSessao: function (usuario) {
      try {
        global.localStorage.setItem('lirios.token', usuario.token || '');
        global.localStorage.setItem('lirios.usuario', JSON.stringify({ nome: usuario.nome, email: usuario.email }));
      } catch (erro) { /* navegador sem armazenamento: o login vale só nesta página */ }
    },

    /**
     * Números da tela Relatórios, calculados com os dados reais carregados.
     * periodo: '30d' | '6m' | 'ano'.
     */
    relatorio: function (periodo, hoje) {
      hoje = hoje || new Date();
      function iso(d) {
        return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
      }
      var inicio;
      if (periodo === 'ano') inicio = new Date(hoje.getFullYear(), 0, 1);
      else if (periodo === '6m') inicio = new Date(hoje.getFullYear(), hoje.getMonth() - 5, 1);
      else inicio = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate() - 29);
      var de = iso(inicio), ate = iso(hoje);

      function dentro(data) { var d = String(data || '').slice(0, 10); return d >= de && d <= ate; }

      var doPeriodo = Banco.atendimentos.filter(function (a) { return dentro(a.data); });

      var porServico = {};
      doPeriodo.forEach(function (a) {
        var nome = a.servico || 'Serviço não informado';
        porServico[nome] = (porServico[nome] || 0) + 1;
      });
      var servicos = Object.keys(porServico).map(function (nome) {
        return { nome: nome, total: porServico[nome] };
      }).sort(function (a, b) { return b.total - a.total || a.nome.localeCompare(b.nome); });

      var meses = [];
      for (var i = 5; i >= 0; i--) {
        var ref = new Date(hoje.getFullYear(), hoje.getMonth() - i, 1);
        var chave = ref.getFullYear() + '-' + String(ref.getMonth() + 1).padStart(2, '0');
        meses.push({
          chave: chave,
          rotulo: ref.toLocaleDateString('pt-BR', { month: 'short' }).replace('.', ''),
          total: Banco.atendimentos.filter(function (a) { return String(a.data).slice(0, 7) === chave; }).length
        });
      }

      return {
        de: de, ate: ate,
        atendimentos: doPeriodo.length,
        novasClientes: Banco.clientes.filter(function (c) { return c.criado_em && dentro(c.criado_em); }).length,
        pendencias: Banco.pendenciasAbertas().length,
        servicos: servicos,
        meses: meses
      };
    },

    /** A data/hora ('AAAA-MM-DD HH:MM') já passou? Compara até o minuto, no horário do computador. */
    horarioJaPassou: function (dataHora) {
      var d = new Date();
      var p = function (n) { return String(n).padStart(2, '0'); };
      var agora = d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes());
      return String(dataHora).replace('T', ' ').slice(0, 16) < agora;
    },

    /** O registro (contrato, atendimento, pendência...) pertence a esta cliente? Por id, não por nome. */
    mesmaCliente: registroDaCliente,

    /** Telas que funcionam sem estar logado: login e recuperação de senha. */
    paginaPublica: function () {
      var doc = global.document;
      return !!(doc && (doc.getElementById('formLogin') || doc.getElementById('formEsqueciSenha') ||
        doc.getElementById('formRedefinirSenha')));
    },

    /** Pede o link de recuperação de senha por e-mail. */
    esqueciSenha: async function (email) {
      if (Banco.modo !== 'api') throw new Error('Servidor indisponível. Ligue a API e tente de novo.');
      return await Banco.pedir('/auth/esqueci-senha', { method: 'POST', corpo: { email: email } });
    },

    /** Define a nova senha usando o link recebido por e-mail. */
    redefinirSenha: async function (token, novaSenha) {
      if (Banco.modo !== 'api') throw new Error('Servidor indisponível. Ligue a API e tente de novo.');
      return await Banco.pedir('/auth/redefinir-senha', { method: 'POST', corpo: { token: token, nova_senha: novaSenha } });
    },

    /** Dados do usuário logado guardados no navegador ({ nome, email }) ou null. */
    usuario: function () {
      try { return JSON.parse(global.localStorage.getItem('lirios.usuario') || 'null'); } catch (erro) { return null; }
    },

    /** Leva para a troca de senha quando a API exige (senha de demonstração). */
    irParaTrocaDeSenha: function () {
      Banco.redirecionando = true;
      var jaNaTela = global.document && global.document.getElementById('formTrocarSenha');
      if (!jaNaTela && global.location) global.location.href = 'configuracoes.html?obrigatorio=1';
    },

    /** Troca a senha do usuário logado. Guarda o token novo que a API devolve. */
    trocarSenha: async function (senhaAtual, novaSenha) {
      if (Banco.modo !== 'api') throw new Error('Servidor indisponível. Ligue a API e tente de novo.');
      var resposta = await Banco.pedir('/auth/trocar-senha', {
        method: 'POST',
        corpo: { senha_atual: senhaAtual, nova_senha: novaSenha }
      });
      Banco.guardarSessao(resposta);
      return resposta;
    },

    limparSessao: function () {
      try {
        global.localStorage.removeItem('lirios.token');
        global.localStorage.removeItem('lirios.usuario');
      } catch (erro) { /* ignora */ }
    },

    /** Encerra a sessão e volta para o login (sem laço se já estiver nele). */
    sair: function () {
      Banco.limparSessao();
      Banco.redirecionando = true;
      if (global.document && !Banco.paginaPublica() && global.location) {
        global.location.href = 'login.html';
      }
    },

    /** Troca o link fixo do menu ("Assistente Lírio") pelo endereço configurado em LIRIO_URL. */
    ajustarLinkLirio: function () {
      if (!Banco.lirioUrl || !global.document) return;
      var links = global.document.querySelectorAll('a[href="http://localhost:8000"]');
      for (var i = 0; i < links.length; i += 1) links[i].setAttribute('href', Banco.lirioUrl);
    },

    carregar: async function () {
      Banco.baseUrl = global.LIRIOS_API || API_PADRAO;

      if (typeof global.fetch !== 'function') {
        Banco.lirioUrl = 'http://localhost:8000';
        Banco.modo = 'local';
        Banco.carregarLocal();
        return Banco.modo;
      }

      try {
        var saude = await Banco.pedir('/health', { timeout: 2500 });
        if (!saude || !saude.ok) throw new Error('banco indisponível');
        Banco.lirioUrl = String(saude.lirio_url || '');

        // A API exige login. Na tela de login só confirmamos que ela existe;
        // nas demais telas, sem token a pessoa volta para o login.
        var naTelaDeLogin = Banco.paginaPublica();
        var naTelaDeSenha = !!(global.document && global.document.getElementById('formTrocarSenha'));
        Banco.modo = 'api';
        if (naTelaDeLogin) return Banco.modo;
        if (!Banco.token()) { Banco.sair(); return Banco.modo; }
        if (naTelaDeSenha) return Banco.modo; // a tela de troca de senha não precisa dos dados

        await Banco.carregarApi();
      } catch (erro) {
        if (erro && erro.status === 401) { Banco.sair(); return 'api'; }
        if (erro && erro.status === 403 && erro.detalhes === 'TROCAR_SENHA') { Banco.irParaTrocaDeSenha(); return 'api'; }
        console.warn('[Banco] API indisponível, usando dados locais:', erro.message);
        if (!Banco.lirioUrl) Banco.lirioUrl = 'http://localhost:8000';   // modo demonstração
        Banco.erro = erro;
        Banco.modo = 'local';
        Banco.carregarLocal();
      }

      return Banco.modo;
    },

    carregarApi: async function () {
      var respostas = await Promise.all([
        Banco.pedir('/clientes'),
        Banco.pedir('/gestacoes'),
        Banco.pedir('/atendimentos'),
        Banco.pedir('/atendimentos/exames'),
        Banco.pedir('/contratos'),
        Banco.pedir('/agenda'),
        Banco.pedir('/pendencias'),
        Banco.pedir('/servicos')
      ]);

      var gestacoes = respostas[1] || [];

      Banco.clientes = (respostas[0] || []).map(function (bruto) {
        return clienteDaApi(bruto, gestacoes);
      });
      Banco.atendimentos = (respostas[2] || []).map(atendimentoDaApi);
      Banco.exames = respostas[3] || [];
      Banco.contratos = (respostas[4] || []).map(contratoDaApi);
      Banco.agenda = (respostas[5] || []).map(agendamentoDaApi);
      Banco.pendencias = (respostas[6] || []).map(pendenciaDaApi);
      Banco.servicos = (respostas[7] || []).map(servicoDaApi);
    },

    carregarLocal: function () {
      Banco.servicos = lerLocal(CHAVE.servicos) || servicosSeed();
      Banco.clientes = lerLocal(CHAVE.clientes) || clientesSeed();
      Banco.atendimentos = lerLocal(CHAVE.atendimentos) || atendimentosSeed();
      Banco.contratos = lerLocal(CHAVE.contratos) || contratosSeed();
      Banco.agenda = lerLocal(CHAVE.agenda) || agendaSeed();
      Banco.pendencias = lerLocal(CHAVE.pendencias) || pendenciasSeed();
      Banco.exames = Banco.montarExames();
    },

    salvarLocal: function (chave, valor) {
      if (Banco.modo === 'local') gravarLocal(chave, valor);
    },

    /** Lista plana de exames, no mesmo formato que a API devolve. */
    montarExames: function () {
      var lista = [];
      Banco.atendimentos.forEach(function (atendimento) {
        (atendimento.exames || []).forEach(function (nome) {
          lista.push({
            cliente_id: atendimento.cliente_id,
            nome: nome,
            data: atendimento.data
          });
        });
      });
      return lista;
    },

    /* ------------------------------- HTTP ---------------------------------- */

    pedir: async function (caminho, opcoes) {
      var config = opcoes || {};
      var controle = typeof AbortController === 'function' ? new AbortController() : null;
      var timer = null;

      if (controle && config.timeout) {
        timer = global.setTimeout(function () { controle.abort(); }, config.timeout);
      }

      try {
        var resposta = await global.fetch(Banco.baseUrl + caminho, {
          method: config.method || 'GET',
          headers: Object.assign({}, config.corpo ? { 'Content-Type': 'application/json' } : {},
            Banco.token() ? { Authorization: 'Bearer ' + Banco.token() } : {}),
          body: config.corpo ? JSON.stringify(config.corpo) : undefined,
          signal: controle ? controle.signal : undefined
        });

        var texto = await resposta.text();
        var dados = null;
        if (texto) {
          try { dados = JSON.parse(texto); } catch (erro) { dados = texto; }
        }

        if (!resposta.ok) {
          var mensagem = (dados && dados.erro) ? dados.erro : 'Erro ' + resposta.status;
          var problema = new Error(mensagem);
          problema.status = resposta.status;
          // Sessão vencida ou token inválido: volta para o login (o próprio login não conta).
          if (resposta.status === 401 && caminho !== '/auth/login') Banco.sair();
          problema.detalhes = dados && dados.detalhes;
          if (resposta.status === 403 && problema.detalhes === 'TROCAR_SENHA') Banco.irParaTrocaDeSenha();
          throw problema;
        }

        return dados;
      } finally {
        if (timer) global.clearTimeout(timer);
      }
    },

    /* ---------------------------- clientes -------------------------------- */

    listarClientes: function (filtro) {
      var busca = normalizar(filtro && filtro.busca);
      var status = normalizar(filtro && filtro.status);

      return Banco.clientes.filter(function (cliente) {
        var combinaBusca = !busca ||
          normalizar(cliente.nome).indexOf(busca) !== -1 ||
          normalizar(cliente.servico).indexOf(busca) !== -1 ||
          normalizar(cliente.email).indexOf(busca) !== -1 ||
          normalizar(cliente.telefone).indexOf(busca) !== -1;
        var combinaStatus = !status || normalizar(cliente.status) === status;
        return combinaBusca && combinaStatus;
      });
    },

    criarCliente: async function (dados) {
      if (Banco.modo === 'api') {
        var bruto = await Banco.pedir('/clientes', {
          method: 'POST',
          corpo: {
            nome: dados.nome,
            cpf: dados.cpf || null,
            data_nascimento: dados.nascimento || null,
            telefone: dados.telefone || null,
            email: dados.email || null,
            cidade: dados.cidade || null,
            servico_principal_id: dados.servico_principal_id || null,
            status: normalizar(dados.status) || 'ativa'
          }
        });
        var gestacoes = await Banco.pedir('/gestacoes');
        var cliente = clienteDaApi(bruto, gestacoes);
        Banco.clientes.push(cliente);
        return cliente;
      }

      var novo = {
        id: proximoId(),
        nome: dados.nome,
        cpf: dados.cpf || '',
        nascimento: dados.nascimento || '',
        telefone: dados.telefone || '',
        email: dados.email || '',
        cidade: dados.cidade || 'Balsas - MA',
        servico_principal_id: dados.servico_principal_id || null,
        servico: dados.servico || '',
        status: dados.status || 'Ativa',
        criado_em: new Date().toISOString().slice(0, 10),
        gestacao: null
      };
      Banco.clientes.push(novo);
      Banco.salvarLocal(CHAVE.clientes, Banco.clientes);
      return novo;
    },

    atualizarCliente: async function (idOuCliente, mudancas) {
      var alvo = typeof idOuCliente === 'object'
        ? idOuCliente
        : Banco.clientes.filter(function (c) { return Number(c.id) === Number(idOuCliente); })[0];

      if (!alvo) throw new Error('Cliente não encontrada.');

      if (Banco.modo === 'api') {
        var corpo = {};
        if ('nome' in mudancas) corpo.nome = mudancas.nome;
        if ('cpf' in mudancas) corpo.cpf = mudancas.cpf || null;
        if ('nascimento' in mudancas) corpo.data_nascimento = mudancas.nascimento || null;
        if ('telefone' in mudancas) corpo.telefone = mudancas.telefone || null;
        if ('email' in mudancas) corpo.email = mudancas.email || null;
        if ('cidade' in mudancas) corpo.cidade = mudancas.cidade || null;
        if ('servico_principal_id' in mudancas) corpo.servico_principal_id = mudancas.servico_principal_id || null;
        if ('status' in mudancas) corpo.status = normalizar(mudancas.status);

        var bruto = await Banco.pedir('/clientes/' + alvo.id, { method: 'PATCH', corpo: corpo });
        var gestacoes = await Banco.pedir('/gestacoes');
        var atualizado = clienteDaApi(bruto, gestacoes);
        atualizado.gestacao = alvo.gestacao;   // preserva o que a ficha já tinha
        Object.assign(alvo, atualizado);
        return alvo;
      }

      Object.keys(mudancas).forEach(function (campo) { alvo[campo] = mudancas[campo]; });
      if ('servico_principal_id' in mudancas) {
        var servico = Banco.servicos.filter(function (s) {
          return Number(s.id) === Number(mudancas.servico_principal_id);
        })[0];
        alvo.servico = servico ? servico.nome : alvo.servico;
      }
      Banco.salvarLocal(CHAVE.clientes, Banco.clientes);
      return alvo;
    },

    removerCliente: async function (cliente) {
      if (Banco.modo === 'api') {
        await Banco.pedir('/clientes/' + cliente.id, { method: 'DELETE' });
        await Banco.carregarApi();
        return;
      }
      Banco.clientes = Banco.clientes.filter(function (c) { return c !== cliente; });
      Banco.salvarLocal(CHAVE.clientes, Banco.clientes);
    },

    /* ---------------------------- gestação -------------------------------- */

    salvarGestacao: async function (cliente, dados) {
      var mapa = {
        dum: dados.dum,
        tipo_parto: PART0_INV[dados.parto] || 'a_definir',
        bebe_nome: dados.bebe || null,
        bebe_sexo: SEXO_INV[dados.sexo] || 'nao_informado',
        movimentacoes: MOV_INV[dados.mov] || 'ativas',
        observacoes: dados.obs || null
      };

      if (Banco.modo === 'api') {
        var bruto;

        if (dados.id) {
          bruto = await Banco.pedir('/gestacoes/' + dados.id, { method: 'PUT', corpo: mapa });
        } else {
          mapa.cliente_id = cliente.id;
          bruto = await Banco.pedir('/gestacoes', { method: 'POST', corpo: mapa });
        }

        cliente.gestacao = {
          id: bruto.id,
          dum: bruto.dum,
          dpp: bruto.dpp,
          parto: ROTULOS.parto[bruto.tipo_parto],
          bebe: bruto.bebe_nome || '',
          sexo: ROTULOS.sexo[bruto.bebe_sexo],
          mov: ROTULOS.mov[bruto.movimentacoes],
          obs: bruto.observacoes || ''
        };
        return cliente.gestacao;
      }

      var dpp = somarDias(dados.dum, 280);
      cliente.gestacao = {
        id: cliente.gestacao ? cliente.gestacao.id : proximoId(),
        dum: dados.dum,
        dpp: dpp,
        parto: dados.parto,
        bebe: dados.bebe,
        sexo: dados.sexo,
        mov: dados.mov,
        obs: dados.obs
      };
      Banco.salvarLocal(CHAVE.clientes, Banco.clientes);
      return cliente.gestacao;
    },

    encerrarGestacao: async function (cliente) {
      if (!cliente.gestacao) return;

      if (Banco.modo === 'api') {
        await Banco.pedir('/gestacoes/' + cliente.gestacao.id + '/encerrar', { method: 'PATCH', corpo: {} });
      }

      cliente.gestacao = null;
      Banco.salvarLocal(CHAVE.clientes, Banco.clientes);
    },

    /* --------------------------- atendimentos ----------------------------- */

    atendimentosDoCliente: function (cliente) {
      return Banco.atendimentos
        .filter(function (registro) { return registroDaCliente(registro, cliente); })
        .sort(function (a, b) { return String(b.data).localeCompare(String(a.data)) || (b.id - a.id); });
    },

    examesDoCliente: function (cliente) {
      return Banco.exames
        .filter(function (exame) { return Number(exame.cliente_id) === Number(cliente.id); })
        .sort(function (a, b) { return String(b.data).localeCompare(String(a.data)); });
    },

    /** Registro completo do atendimento (anotações, exames, estado emocional). */
    detalharAtendimento: async function (registro) {
      if (Banco.modo !== 'api') return registro;
      var bruto = await Banco.pedir('/atendimentos/' + registro.id);
      return atendimentoDaApi(bruto);
    },

    criarAtendimento: async function (dados) {
      if (Banco.modo === 'api') {
        var bruto = await Banco.pedir('/atendimentos', {
          method: 'POST',
          corpo: {
            cliente_id: dados.cliente_id,
            servico_id: dados.servico_id || null,
            profissional_id: dados.profissional_id || null,
            data_atendimento: dados.data,
            anotacoes: dados.anotacoes || null,
            bpm: dados.bpm ? Number(dados.bpm) : null,
            movimentacoes: dados.movimentacoes || null,
            estado_emocional: dados.emocional || null,
            exames: dados.exames || []
          }
        });

        var atendimento = atendimentoDaApi(bruto);
        Banco.atendimentos.unshift(atendimento);
        (bruto.exames || []).forEach(function (exame) {
          Banco.exames.push({ cliente_id: bruto.cliente_id, nome: exame.nome, data: bruto.data_atendimento });
        });
        return atendimento;
      }

      var novo = {
        id: proximoId(),
        cliente_id: dados.cliente_id,
        cliente: dados.cliente,
        servico: dados.servico,
        data: dados.data,
        profissional: dados.profissional,
        anotacoes: dados.anotacoes,
        bpm: dados.bpm,
        movimentacoes: dados.movimentacoes,
        exames: dados.exames || [],
        emocional: dados.emocional
      };
      Banco.atendimentos.unshift(novo);
      Banco.exames = Banco.montarExames();
      Banco.salvarLocal(CHAVE.atendimentos, Banco.atendimentos);
      return novo;
    },

    removerAtendimento: async function (atendimento) {
      if (Banco.modo === 'api') {
        await Banco.pedir('/atendimentos/' + atendimento.id, { method: 'DELETE' });
        Banco.atendimentos = Banco.atendimentos.filter(function (a) { return a.id !== atendimento.id; });
        Banco.exames = Banco.exames.filter(function (e) { return Number(e.cliente_id) !== Number(atendimento.cliente_id) || e.data !== atendimento.data; });
        return;
      }
      Banco.atendimentos = Banco.atendimentos.filter(function (a) { return a !== atendimento; });
      Banco.exames = Banco.montarExames();
      Banco.salvarLocal(CHAVE.atendimentos, Banco.atendimentos);
    },

    /* ----------------------------- contratos ------------------------------ */

    contratoDoCliente: function (cliente, servico) {
      return Banco.contratos.filter(function (contrato) {
        return registroDaCliente(contrato, cliente) &&
          (!servico || normalizar(contrato.servico) === normalizar(servico));
      })[0] || null;
    },

    assinarContrato: async function (contrato) {
      if (Banco.modo === 'api') {
        var bruto = await Banco.pedir('/contratos/' + contrato.id + '/assinar', { method: 'PATCH', corpo: {} });
        Object.assign(contrato, contratoDaApi(bruto));
        await Banco.recarregarPendencias(); // a API pode ter resolvido a pendência de contrato
      } else {
        contrato.status = 'Assinado';
        contrato.assinado = true;
        Banco.salvarLocal(CHAVE.contratos, Banco.contratos);
        sincronizarPendenciaContratoLocal(contrato.cliente, contrato.cliente_id);
      }
      return contrato;
    },

    criarContrato: async function (dados) {
      if (Banco.modo === 'api') {
        var bruto = await Banco.pedir('/contratos', {
          method: 'POST',
          corpo: {
            cliente_id: dados.cliente_id,
            servico_id: dados.servico_id,
            valor: dados.valor || 0
          }
        });
        var contrato = contratoDaApi(bruto);
        Banco.contratos.push(contrato);
        await Banco.recarregarPendencias(); // a API pode ter criado a pendência de contrato
        return contrato;
      }

      var novo = {
        id: proximoId(),
        cliente_id: dados.cliente_id,
        cliente: dados.cliente,
        servico_id: dados.servico_id,
        servico: dados.servico,
        status: 'Pendente',
        assinado: false,
        valor: dados.valor || 0
      };
      Banco.contratos.push(novo);
      Banco.salvarLocal(CHAVE.contratos, Banco.contratos);
      sincronizarPendenciaContratoLocal(novo.cliente, novo.cliente_id);
      return novo;
    },

    totaisContratos: function () {
      var total = Banco.contratos.length;
      var assinados = Banco.contratos.filter(function (c) { return c.assinado; }).length;
      return { total: total, assinados: assinados, pendentes: total - assinados };
    },

    /* ------------------------------- agenda ------------------------------- */

    /** Agrupa os agendamentos por dia, no formato que a tela usa. */
    eventosPorDia: function () {
      var mapa = {};

      Banco.agenda.forEach(function (agendamento) {
        var iso = String(agendamento.inicio).slice(0, 10);
        mapa[iso] = mapa[iso] || [];
        mapa[iso].push({
          id: agendamento.id,
          t: String(agendamento.inicio).slice(11, 16),
          w: agendamento.cliente,
          servico: agendamento.servico,
          observacao: agendamento.observacao,
          status: agendamento.status,
          c: ['peach', 'rose', 'clay'][agendamento.id % 3]
        });
      });

      Object.keys(mapa).forEach(function (iso) {
        mapa[iso].sort(function (a, b) { return a.t.localeCompare(b.t); });
      });

      return mapa;
    },

    criarAgendamento: async function (dados) {
      if (Banco.horarioJaPassou(dados.inicio)) throw new Error('Não é possível agendar em data ou horário que já passou.');
      if (Banco.modo === 'api') {
        var bruto = await Banco.pedir('/agenda', {
          method: 'POST',
          corpo: {
            cliente_id: dados.cliente_id,
            servico_id: dados.servico_id,
            inicio: dados.inicio,
            observacao: dados.observacao || null
          }
        });
        var agendamento = agendamentoDaApi(bruto);
        Banco.agenda.push(agendamento);
        return agendamento;
      }

      // modo local: mesma regra de conflito da API
      var servicoDaConsulta = Banco.servicoPorNome(dados.servico);
      var duracaoNova = (servicoDaConsulta && Number(servicoDaConsulta.duracao_min)) || 60;
      var comecoNovo = new Date(String(dados.inicio).replace(' ', 'T')).getTime();
      var fimNovo = comecoNovo + duracaoNova * 60000;
      var ocupado = Banco.agenda.some(function (outro) {
        if (outro.status !== 'agendado') return false;
        var c = new Date(String(outro.inicio).replace(' ', 'T')).getTime();
        return c < fimNovo && c + (outro.duracao_min || 60) * 60000 > comecoNovo;
      });
      if (ocupado) throw new Error('Já existe uma consulta nesse horário.');

      var novo = {
        id: proximoId(),
        cliente: dados.cliente,
        servico: dados.servico,
        inicio: dados.inicio,
        duracao_min: duracaoNova,
        status: 'agendado',
        observacao: dados.observacao || ''
      };
      Banco.agenda.push(novo);
      Banco.salvarLocal(CHAVE.agenda, Banco.agenda);
      return novo;
    },

    /** Reagenda e/ou altera serviço e observação de uma consulta (RF08). */
    atualizarAgendamento: async function (id, dados) {
      var atual = Banco.agenda.filter(function (a) { return a.id === id; })[0];
      if (!atual) throw new Error('Agendamento não encontrado.');

      var inicioNovo = dados.inicio || atual.inicio;
      var mudouHorario = String(inicioNovo).slice(0, 16) !== String(atual.inicio).slice(0, 16);
      if (mudouHorario && Banco.horarioJaPassou(inicioNovo)) {
        throw new Error('Não é possível reagendar para data ou horário que já passou.');
      }

      if (Banco.modo === 'api') {
        var corpo = {};
        if (mudouHorario) corpo.inicio = inicioNovo;
        if (dados.servico_id && Number(dados.servico_id) !== Number(atual.servico_id)) corpo.servico_id = dados.servico_id;
        if ('observacao' in dados && (dados.observacao || '') !== (atual.observacao || '')) {
          corpo.observacao = dados.observacao || null;
        }
        if (!Object.keys(corpo).length) return atual;

        var bruto = await Banco.pedir('/agenda/' + id, { method: 'PUT', corpo: corpo });
        Object.assign(atual, agendamentoDaApi(bruto));
        return atual;
      }

      // modo local: mesma regra de conflito da API
      if (mudouHorario) {
        var comeco = new Date(String(inicioNovo).replace(' ', 'T')).getTime();
        var fim = comeco + (atual.duracao_min || 60) * 60000;
        var conflito = Banco.agenda.some(function (outro) {
          if (outro.id === id || outro.status !== 'agendado') return false;
          var c = new Date(String(outro.inicio).replace(' ', 'T')).getTime();
          return c < fim && c + (outro.duracao_min || 60) * 60000 > comeco;
        });
        if (conflito) throw new Error('Já existe uma consulta nesse horário.');

        // o lembrete antigo (status guardado) não vale para a nova data
        var guardados = lerLocal('lirios.lembretes') || {};
        delete guardados[id];
        gravarLocal('lirios.lembretes', guardados);
      }

      atual.inicio = inicioNovo;
      if (dados.servico) atual.servico = dados.servico;
      if ('observacao' in dados) atual.observacao = dados.observacao || '';
      Banco.salvarLocal(CHAVE.agenda, Banco.agenda);
      return atual;
    },

    removerAgendamento: async function (id) {
      if (Banco.modo === 'api') {
        await Banco.pedir('/agenda/' + id, { method: 'DELETE' });
      }
      Banco.agenda = Banco.agenda.filter(function (a) { return a.id !== id; });
      Banco.salvarLocal(CHAVE.agenda, Banco.agenda);
    },

    definirStatusAgendamento: async function (id, status) {
      if (Banco.modo === 'api') {
        var bruto = await Banco.pedir('/agenda/' + id + '/status', { method: 'PATCH', corpo: { status: status } });
        var alvo = Banco.agenda.filter(function (a) { return a.id === id; })[0];
        if (alvo) Object.assign(alvo, agendamentoDaApi(bruto));
        return;
      }
      Banco.agenda.forEach(function (a) { if (a.id === id) a.status = status; });
      Banco.salvarLocal(CHAVE.agenda, Banco.agenda);
    },

    /* ----------------------------- pendências ----------------------------- */

    recarregarPendencias: async function () {
      if (Banco.modo !== 'api') return;
      var lista = await Banco.pedir('/pendencias');
      Banco.pendencias = (lista || []).map(pendenciaDaApi);
    },

    pendenciasAbertas: function () {
      return Banco.pendencias.filter(function (p) { return p.status === 'aberta'; });
    },

    resolverPendencia: async function (pendencia) {
      if (Banco.modo === 'api') {
        var bruto = await Banco.pedir('/pendencias/' + pendencia.id + '/resolver', { method: 'PATCH', corpo: {} });
        Object.assign(pendencia, pendenciaDaApi(bruto));
      } else {
        pendencia.status = 'resolvida';
        Banco.salvarLocal(CHAVE.pendencias, Banco.pendencias);
      }
      return pendencia;
    },

    // ---- Documentos anexados à ficha (PDF, imagem, Word, TXT) ----------------
    DOCUMENTO_MAX_BYTES: 5 * 1024 * 1024,
    DOCUMENTO_MAX_BYTES_LOCAL: 600 * 1024,   // modo local usa o localStorage do navegador

    listarDocumentos: async function (clienteId) {
      if (Banco.modo === 'api') {
        return await Banco.pedir('/documentos?cliente_id=' + encodeURIComponent(clienteId));
      }
      return (lerLocal(CHAVE.documentos) || [])
        .filter(function (d) { return Number(d.cliente_id) === Number(clienteId); })
        .map(function (d) {
          return { id: d.id, cliente_id: d.cliente_id, nome: d.nome, tipo_mime: d.tipo_mime,
                   tamanho: d.tamanho, criado_em: d.criado_em };
        })
        .reverse();
    },

    adicionarDocumento: async function (clienteId, arquivo) {
      var limite = Banco.modo === 'api' ? Banco.DOCUMENTO_MAX_BYTES : Banco.DOCUMENTO_MAX_BYTES_LOCAL;
      if (!arquivo) throw new Error('Escolha um arquivo.');
      if (arquivo.size > limite) {
        throw new Error('O arquivo passa de ' + Math.round(limite / 1024 / 1024 * 10) / 10 + ' MB' +
          (Banco.modo === 'api' ? '.' : ' (limite do modo sem servidor).'));
      }

      var dataUrl = await new Promise(function (resolver, rejeitar) {
        var leitor = new global.FileReader();
        leitor.onload = function () { resolver(String(leitor.result)); };
        leitor.onerror = function () { rejeitar(new Error('Não foi possível ler o arquivo.')); };
        leitor.readAsDataURL(arquivo);
      });

      if (Banco.modo === 'api') {
        return await Banco.pedir('/documentos', {
          method: 'POST',
          corpo: { cliente_id: clienteId, nome: arquivo.name, conteudo_base64: dataUrl }
        });
      }

      var todos = lerLocal(CHAVE.documentos) || [];
      var novo = {
        id: proximoId(), cliente_id: clienteId, nome: arquivo.name,
        tipo_mime: arquivo.type || 'application/octet-stream', tamanho: arquivo.size,
        criado_em: new Date().toISOString().slice(0, 19).replace('T', ' '),
        dataUrl: dataUrl
      };
      todos.push(novo);
      if (!gravarLocal(CHAVE.documentos, todos)) {
        throw new Error('Sem espaço no navegador para guardar este arquivo.');
      }
      return novo;
    },

    /** Abre o arquivo numa aba nova (ou baixa, se o navegador bloquear a aba). */
    abrirDocumento: async function (documento) {
      var janela = global.open('', '_blank');
      var endereco;

      try {
        if (Banco.modo === 'api') {
          var resposta = await global.fetch(Banco.baseUrl + '/documentos/' + documento.id + '/arquivo', {
            headers: Banco.token() ? { Authorization: 'Bearer ' + Banco.token() } : {}
          });
          if (resposta.status === 401) Banco.sair();
          if (!resposta.ok) throw new Error('Não foi possível abrir o documento.');
          endereco = global.URL.createObjectURL(await resposta.blob());
        } else {
          var guardado = (lerLocal(CHAVE.documentos) || []).filter(function (d) { return d.id === documento.id; })[0];
          if (!guardado) throw new Error('Documento não encontrado.');
          // o Chrome bloqueia abrir endereços data: direto; convertemos em blob
          endereco = global.URL.createObjectURL(await (await global.fetch(guardado.dataUrl)).blob());
        }
      } catch (erro) {
        if (janela) janela.close();
        throw erro;
      }

      if (janela) {
        janela.location.href = endereco;
      } else {
        var link = global.document.createElement('a');
        link.href = endereco;
        link.download = documento.nome;
        global.document.body.appendChild(link);
        link.click();
        link.remove();
      }
    },

    removerDocumento: async function (id) {
      if (Banco.modo === 'api') {
        await Banco.pedir('/documentos/' + id, { method: 'DELETE' });
        return;
      }
      gravarLocal(CHAVE.documentos, (lerLocal(CHAVE.documentos) || []).filter(function (d) { return d.id !== id; }));
    },

    criarPendencia: async function (dados) {
      if (Banco.modo === 'api') {
        var bruto = await Banco.pedir('/pendencias', {
          method: 'POST',
          corpo: { cliente_id: dados.cliente_id, tipo: dados.tipo, descricao: dados.descricao }
        });
        var pendencia = pendenciaDaApi(bruto);
        Banco.pendencias.push(pendencia);
        return pendencia;
      }

      var novo = {
        id: proximoId(),
        cliente_id: dados.cliente_id,
        cliente: dados.cliente,
        tipo: dados.tipo || 'outro',
        descricao: dados.descricao,
        status: 'aberta'
      };
      Banco.pendencias.push(novo);
      Banco.salvarLocal(CHAVE.pendencias, Banco.pendencias);
      return novo;
    },

    /* ------------------------------ serviços ------------------------------ */

    servicoPorNome: function (nome) {
      return Banco.servicos.filter(function (s) { return normalizar(s.nome) === normalizar(nome); })[0] || null;
    },

    criarServico: async function (dados) {
      if (Banco.modo === 'api') {
        var bruto = await Banco.pedir('/servicos', { method: 'POST', corpo: dados });
        var servico = servicoDaApi(bruto);
        Banco.servicos.push(servico);
        return servico;
      }

      var novo = {
        id: proximoId(),
        nome: dados.nome,
        descricao: dados.descricao || '',
        duracao_min: Number(dados.duracao_min) || 60,
        valor: Number(dados.valor) || 0,
        ativo: 1
      };
      Banco.servicos.push(novo);
      Banco.salvarLocal(CHAVE.servicos, Banco.servicos);
      return novo;
    },

    atualizarServico: async function (servico, dados) {
      if (Banco.modo === 'api') {
        var bruto = await Banco.pedir('/servicos/' + servico.id, {
          method: 'PUT',
          corpo: {
            nome: dados.nome,
            descricao: dados.descricao || null,
            duracao_min: Number(dados.duracao_min) || 60,
            valor: Number(dados.valor) || 0,
            ativo: servico.ativo !== 0
          }
        });
        Object.assign(servico, servicoDaApi(bruto));
      } else {
        servico.nome = dados.nome;
        servico.descricao = dados.descricao || '';
        servico.duracao_min = Number(dados.duracao_min) || 60;
        servico.valor = Number(dados.valor) || 0;
        Banco.salvarLocal(CHAVE.servicos, Banco.servicos);
      }
      return servico;
    },

    /* --------------------------- resumo inteligente ------------------------ */

    /**
     * Pede à API o resumo da cliente (modelo de linguagem, ou resumo básico se
     * não houver chave). Devolve { linhas, origem, aviso } ou null no modo local.
     */
    gerarResumoIA: async function (cliente) {
      if (Banco.modo !== 'api' || !cliente || !cliente.id) return null;
      return Banco.pedir('/resumo-ia/' + cliente.id, { method: 'POST', timeout: 40000 });
    },

    /* ------------------------------ lembretes ----------------------------- */

    /** Lembretes das consultas de um dia (padrão: amanhã). */
    carregarLembretes: async function (dia) {
      var alvo = dia || somarDias(hojeISO(), 1);

      if (Banco.modo === 'api') {
        var resposta = await Banco.pedir('/lembretes?data=' + alvo);
        Banco.lembretes = resposta.lembretes;
        return Banco.lembretes;
      }

      // modo local: monta a partir da agenda e guarda o status no navegador
      var guardados = lerLocal('lirios.lembretes') || {};
      Banco.lembretes = Banco.agenda
        .filter(function (a) { return String(a.inicio).slice(0, 10) === alvo && a.status === 'agendado'; })
        .map(function (a) {
          var cliente = Banco.clientes.filter(function (c) { return c.nome === a.cliente; })[0];
          var telefone = cliente ? cliente.telefone : '';
          var mensagem = Banco.montarMensagemLembrete(a);
          var estado = guardados[a.id] || {};
          return {
            id: a.id, agendamento_id: a.id, cliente: a.cliente, servico: a.servico,
            inicio: a.inicio, telefone: telefone, mensagem: mensagem,
            status: estado.status || 'pendente',
            link_whatsapp: Banco.linkWhatsApp(telefone, mensagem)
          };
        })
        .sort(function (x, y) { return String(x.inicio).localeCompare(String(y.inicio)); });
      return Banco.lembretes;
    },

    marcarLembrete: async function (lembrete, status) {
      if (Banco.modo === 'api') {
        var atualizado = await Banco.pedir('/lembretes/' + lembrete.id + '/status', {
          method: 'PATCH', corpo: { status: status }
        });
        lembrete.status = atualizado.status;
      } else {
        var guardados = lerLocal('lirios.lembretes') || {};
        guardados[lembrete.id] = { status: status };
        gravarLocal('lirios.lembretes', guardados);
        lembrete.status = status;
      }
      return lembrete;
    },

    /** Linha que convida a cliente a conversar com o Lírio (vazia se não houver endereço). */
    linhaLirio: function (texto) {
      return Banco.lirioUrl ? ' ' + texto + ' ' + Banco.lirioUrl : '';
    },

    montarMensagemLembrete: function (ag) {
      var dia = String(ag.inicio).slice(0, 10).split('-');
      return 'Olá, ' + String(ag.cliente).trim().split(' ')[0] + '! Passando para lembrar da sua consulta de ' +
        ag.servico + ' no Instituto Lírios, no dia ' + dia[2] + '/' + dia[1] + '/' + dia[0] + ', às ' +
        String(ag.inicio).slice(11, 16) + '. Pode confirmar sua presença? Dra. Katlhen Carvalho.' +
        Banco.linhaLirio('Tem dúvida sobre o preparo? Pergunte ao Lírio, nosso assistente:');
    },

    /** Mensagem enviada logo depois de marcar o atendimento. Aberta: convida a tirar dúvidas no chat. */
    montarMensagemConfirmacao: function (ag, gestante) {
      var dia = String(ag.inicio).slice(0, 10).split('-');
      var hh = String(ag.inicio).slice(11, 13);
      var mm = String(ag.inicio).slice(14, 16);
      var hora = hh + 'h' + (mm && mm !== '00' ? mm : '');
      var texto = 'Olá, ' + String(ag.cliente).trim().split(' ')[0] + '! Seu agendamento foi confirmado com sucesso! \uD83D\uDC97\n\n' +
        '\uD83D\uDCC5 Serviço: ' + ag.servico + '\n' +
        '\uD83D\uDCC6 Data: ' + dia[2] + '/' + dia[1] + '/' + dia[0] + '\n' +
        '\uD83D\uDD5B Horário: ' + hora + '\n' +
        '\uD83D\uDCCD Local: Instituto Lírios\n\n';
      if (Banco.lirioUrl) {
        texto += '\uD83C\uDF38 Conheça o Lírio, nosso assistente virtual! ' + (gestante
          ? 'Ele está disponível para ajudar você, esclarecer dúvidas sobre o pré-natal, o parto e a amamentação e fornecer orientações sobre seu atendimento sempre que precisar.'
          : 'Ele está disponível para ajudar você, esclarecer dúvidas e fornecer orientações sobre seu atendimento sempre que precisar.') + '\n' +
          'Acesse nosso chat para conversar com ele: ' + Banco.lirioUrl + '\n';
      }
      texto += 'Em caso de emergência, ligue 192.\n\nAtenciosamente,\nDra. Katlhen Carvalho | Instituto Lírios';
      return texto;
    },

    linkWhatsApp: function (telefone, mensagem) {
      var d = String(telefone || '').replace(/\D/g, '');
      if (d.length === 10 || d.length === 11) d = '55' + d;
      return /^55\d{10,11}$/.test(d) ? 'https://api.whatsapp.com/send?phone=' + d + '&text=' + encodeURIComponent(mensagem) : null;
    },

    /* ------------------------------ dashboard ----------------------------- */

    carregarDashboard: async function () {
      if (Banco.modo === 'api') {
        Banco.dashboard = await Banco.pedir('/dashboard');
      } else {
        var hoje = hojeISO();
        Banco.dashboard = {
          consultas_hoje: Banco.agenda.filter(function (a) {
            return String(a.inicio).slice(0, 10) === hoje && a.status === 'agendado';
          }).length,
          partos_previstos: Banco.clientes.filter(function (c) {
            return c.gestacao && c.gestacao.dpp >= hoje;
          }).length,
          pendencias_abertas: Banco.pendenciasAbertas().length,
          agenda_hoje: Banco.agenda
            .filter(function (a) { return String(a.inicio).slice(0, 10) === hoje && a.status !== 'cancelado'; })
            .map(function (a) {
              return { inicio: a.inicio, cliente: a.cliente, servico: a.servico, status: a.status };
            }),
          proximos_partos: Banco.clientes
            .filter(function (c) { return c.gestacao && c.gestacao.dpp; })
            .map(function (c) { return { cliente: c.nome, dpp: c.gestacao.dpp }; })
            .sort(function (a, b) { return a.dpp.localeCompare(b.dpp); })
            .slice(0, 5),
          pendencias: Banco.pendenciasAbertas().slice(0, 5)
        };
      }
      return Banco.dashboard;
    }
  };

  global.Banco = Banco;
})(window);
