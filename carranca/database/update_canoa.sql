-- update_canoa.sql
-- Pending DB changes, to apply first on canoa_dev, then on canoa (production).
-- Only PENDING sections live here: after a deploy has applied them to both schemas, they leave the
-- file (git history keeps them; the last full version is 0cda2dd, β 6.18).
--
-- Schema-independent: no `canoa.` prefixes. Set the target schema below, in the
-- `set search_path` line and in the guard's `expected`; a mismatch stops the script.
-- Unqualified names in the views are bound to it at creation time.
-- Run the whole script (DBeaver: Alt+X), not statement by statement.
-- Idempotent: it can run again on a DB that already has (part of) it.
-- Jinja placeholders in a text: write them [[name]] and wrap the text in replace(replace(.., '[[', '{{'), ']]', '}}');
-- DBeaver takes a literal {{name}} for a parameter to bind, and binding it overwrites the placeholder.
--
-- Equipe da Canoa -- 2026
-- mgd 2026-10-24
-- cSpell:ignore aboutapp documentbody regclass appmenu menuheaders

set search_path to canoa_dev;  -- ⚠️ canoa_dev for testing, canoa for production; same name in `expected` below
set canoa.app_version to '6.19';  -- ⚠️ the app version of this deploy: db_updates gets it, the check after commit compares it

begin;

-- guard: stops (rollback) when the schema in effect is not the expected one
do $$
declare
  expected constant text := 'canoa_dev';  -- ⚠️ same name as the set search_path line
begin
  if current_schema() is distinct from expected then
    raise exception 'update_canoa.sql: ERROR wrong schema [%], expected [%]. Nothing was applied (rollback).', current_schema(), expected;
  end if;
  -- pre-check: what the script needs, before it changes anything
  if to_regclass('db_updates') is null then
    raise exception 'update_canoa.sql: ERROR table [db_updates] is missing in schema [%]. Nothing was applied (rollback).', current_schema();
  end if;
  raise notice 'START db [%] schema [%] version [%]', current_database(), current_schema(),
               (select number from db_version order by id desc limit 1);
  raise notice 'Success ends with a SUCCESS line. If the script stops with an ERROR, nothing was applied (rollback).';
end $$;

-- ============================================================================
-- 2026-12-01 aboutApp link: the validator's name is data_validate (its GitHub repo), no longer "Adapta Parser"
-- ============================================================================

update ui_items itm
   set text = replace(itm.text, '>Adapta Parser</a>', '>data_validate</a>')
  from ui_sections sec
 where sec.id = itm.id_section and sec.name_lower = 'aboutapp'
   and itm.name_lower = 'documentbody' and itm.text like '%>Adapta Parser</a>%';

-- ============================================================================
-- 2026-12-01 appMenu: the main menu's strings, one row each (templates/includes/main_menu.json.j2, the structure with text
-- placeholders, refers to them by name, in double braces; an item's tooltip is <key>Title). Edit them here or in the DB, as any UI text.
-- ============================================================================

insert into ui_items (id_section, name, text, description)
select sec.id, v.name, replace(replace(v.text, '[[', '{{'), ']]', '}}'), 'main menu (templates/includes/main_menu.json.j2)'
  from ui_sections sec
  cross join (values
    ('validate', 'Valida&ccedil;&atilde;o'),
    ('receiveFile', 'Enviar Arquivo ou Link'),
    ('receiveFileTitle', 'Abre formul&aacute;rio para enviar um arquivo local ZIP ou do Google Drive ao processo de valida&ccedil;&atilde;o'),
    ('receivedFiles', 'Ver Envios e Resultados'),
    ('receivedFilesTitle', 'Abre grid dos arquivos enviados ao processo de valida&ccedil;&atilde;o e resultados'),
    ('sepValidate', 'Validar Vis&iacute;veis'),
    ('sepValidateTitle', 'Abre grid dos setores estrat&eacute;gicos vis&iacute;veis, para validar as suas submiss&otilde;es'),
    ('strategicSector', 'Setores Estrat&eacute;gicos'),
    ('sepInsert', 'Inser&ccedil;&atilde;o'),
    ('sepInsertTitle', 'Abre formul&aacute;rio para adicionar um setor estrat&eacute;gico'),
    ('sepEdit', 'Edi&ccedil;&atilde;o'),
    ('sepEditTitle', 'Abre grid para editar ou remover setores estrat&eacute;gicos'),
    ('sepMgmt', 'Gest&atilde;o'),
    ('sepMgmtTitle', 'Abre grid de atribui&ccedil;&atilde;o de gestores a setores estrat&eacute;gicos'),
    ('sepEditOwn', 'Edi&ccedil;&atilde;o'),
    ('sepEditOwnTitle', 'Abre grid para editar os seus setores estrat&eacute;gicos'),
    ('schema', 'Esquemas'),
    ('scmInsert', 'Inser&ccedil;&atilde;o'),
    ('scmInsertTitle', 'Abre formul&aacute;rio para adicionar um esquema'),
    ('scmEdit', 'Edi&ccedil;&atilde;o'),
    ('scmEditTitle', 'Abre grid para editar ou remover esquemas'),
    ('scmExport', 'Exporta&ccedil;&atilde;o'),
    ('scmExportTitle', 'Abre a pagina para exportar os esquemas ao BD'),
    ('spatialData', 'Dados Espaciais'),
    ('spdInsert', 'Inser&ccedil;&atilde;o'),
    ('spdInsertTitle', 'Abre formul&aacute;rio para adicionar dados espaciais'),
    ('spdMgmt', 'Gest&atilde;o'),
    ('spdMgmtTitle', 'Abre grid de gest&atilde;o'),
    ('spdDownload', 'Baixar Arquivos'),
    ('spdDownloadTitle', 'Abre grid de download'),
    ('documents', 'Documentos'),
    ('docSpec', 'Especifica&ccedil;&atilde;o'),
    ('docSpecTitle', 'Abre documento ''Especifica&ccedil;&atilde;o de Requisitos e Formatos'' em outra aba'),
    ('docPrivacy', 'Pol&iacute;tica de Privacidade'),
    ('docPrivacyTitle', 'Exibe documento de pol&iacute;tica de privacidade do aplicativo'),
    ('docTerms', 'Termos de Uso'),
    ('docTermsTitle', 'Exibe documento de termos de uso do aplicativo'),
    ('docAbout', 'Sobre [[ app_name ]]'),
    ('docAboutTitle', 'Mostra informa&ccedil;&atilde;o sobre o aplicativo'),
    ('userRole', 'Usu&aacute;rio&nbsp;[[ j_user.role ]]'),
    ('userRoleTitle', 'O seu rol em [[ app_name ]]'),
    ('passwordChange', 'Mudar Senha'),
    ('passwordChangeTitle', 'Abre formul&aacute;rio para alterar sua senha'),
    ('emailCheck', 'Confirmar envio de e-mail'),
    ('emailCheckTitle', 'Lhe envia um e-mail de teste'),
    ('emailVerify', 'Verificar endere&ccedil;o de e-mail'),
    ('emailVerifyTitle', 'Inicia o processo de verifica&ccedil;&atilde;o de e-mail'),
    ('sessionEndPower', 'Sair de [[ app_name ]]'),
    ('sessionEndPowerTitle', 'Encerramento da sess&atilde;o (Shift+clique limpa o cache da UI e mant&eacute;m a sess&atilde;o)'),
    ('sessionEnd', 'Sair de [[ app_name ]]'),
    ('sessionEndTitle', 'Encerramento da sess&atilde;o')
  ) as v(name, text)
 where sec.name_lower = 'appmenu'
on conflict (id_section, name) do update set text = excluded.text
 where ui_items.text is distinct from excluded.text;

-- appMenu.menuHeaders: the menu's first version (the five headers as one JSON), replaced by the strings above
delete from ui_items itm
 using ui_sections sec
 where sec.id = itm.id_section and sec.name_lower = 'appmenu' and itm.name_lower = 'menuheaders';

-- ============================================================================
-- 2026-12-02 UI texts: raw accented characters -> HTML entities (tools/encode-for-ui_items-table.py), 134 texts
-- of canoa_dev. Left out: the e-mail texts (kind email: UTF-8 by rule), sepLogGrid.jsonOperation (grid cells show
-- plain text) and scmNewEdit.nameInputPattern (a regex in a WTForms attribute, escaped there).
-- A row changes only while its text is still the raw one (`itm.text = <raw>`): a text that differs is left alone.
-- A text with line breaks is an E'...' literal (backslash-r backslash-n escapes): one line, whatever the file's line endings.
-- ============================================================================

update ui_items itm set text = 'Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao preparar o documento, impossibilitando sua exibi&ccedil;&atilde;o.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'displaydoc' and itm.name_lower = 'displaydocexception'
   and itm.text = 'Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao preparar o documento, impossibilitando sua exibição.';
update ui_items itm set text = 'O documento ''{0}'' n&atilde;o foi localizado.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'displaydoc' and itm.name_lower = 'documentnotfound'
   and itm.text = 'O documento ''{0}'' não foi localizado.';
update ui_items itm set text = 'E&#8209;mail enviado com sucesso. Confira sua caixa de entrada para confirmar o recebimento.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'emailtotestemail' and itm.name_lower = 'emailsentsuccess'
   and itm.text = 'E‑mail enviado com sucesso. Confira sua caixa de entrada para confirmar o recebimento.';
update ui_items itm set text = 'Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao processar sua entrada no sistema, por favor tente novamente mais tarde.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'login' and itm.name_lower = 'loginexception'
   and itm.text = 'Ocorreu um erro [<code>Código {0}</code>] ao processar sua entrada no sistema, por favor tente novamente mais tarde.';
update ui_items itm set text = 'Sua fun&ccedil;&atilde;o `{0}` n&atilde;o est&aacute; mais dispon&iacute;vel em Canoa. Por favor, pe&ccedil;a ao administrador para atribuir uma nova fun&ccedil;&atilde;o a voc&ecirc;.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'login' and itm.name_lower = 'rolenotfound'
   and itm.text = 'Sua função `{0}` não está mais disponível em Canoa. Por favor, peça ao administrador para atribuir uma nova função a você.';
update ui_items itm set text = 'No momento, o usu&aacute;rio est&aacute; inhabilitado para acessar o sistema.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'login' and itm.name_lower = 'userisdisabled'
   and itm.text = 'No momento, o usuário está inhabilitado para acessar o sistema.';
update ui_items itm set text = 'Usu&aacute;rio'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'login' and itm.name_lower = 'userlabel'
   and itm.text = 'Usuário';
update ui_items itm set text = 'Usu&aacute;rio desconhecido ou senha incorreta.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'login' and itm.name_lower = 'userorpwdiswrong'
   and itm.text = 'Usuário desconhecido ou senha incorreta.';
update ui_items itm set text = 'Houve um error  [<code>C&oacute;digo {0}</code>] ao processar ou salvar a nova senha.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordchange' and itm.name_lower = 'msgexception'
   and itm.text = 'Houve um error  [<code>Código {0}</code>] ao processar ou salvar a nova senha.';
update ui_items itm set text = '<b>A senha foi alterada com sucesso.</b> Clique no bot&atilde;o abaixo para entrar novamente.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordchange' and itm.name_lower = 'msgsuccess'
   and itm.text = '<b>A senha foi alterada com sucesso.</b> Clique no botão abaixo para entrar novamente.';
update ui_items itm set text = 'A senha informada j&aacute; foi utilizada. Por favor, forne&ccedil;a uma senha diferente.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordchange' and itm.name_lower = 'passwordsareequal'
   and itm.text = 'A senha informada já foi utilizada. Por favor, forneça uma senha diferente.';
update ui_items itm set text = 'A senha atual informada n&atilde;o confere. '
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordchange' and itm.name_lower = 'passwordwrong'
   and itm.text = 'A senha atual informada não confere. ';
update ui_items itm set text = 'Sua conta n&atilde;o permite, no momento, que voc&ecirc; inicie o processo de recupera&ccedil;&atilde;o de senha [<code>C&oacute;digo {0}</code>].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordrecovery' and itm.name_lower = 'cannotrequestpwrecovery'
   and itm.text = 'Sua conta não permite, no momento, que você inicie o processo de recuperação de senha [<code>C&oacute;digo {0}</code>].';
update ui_items itm set text = 'Houve uma falha no processo de gera&ccedil;&atilde;o/armazenamento do token [{0}]. Por favor, tente mais tarde.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordrecovery' and itm.name_lower = 'cannotsavetoken'
   and itm.text = 'Houve uma falha no processo de geração/armazenamento do token [{0}]. Por favor, tente mais tarde.';
update ui_items itm set text = 'O e-mail informado n&atilde;o est&aacute; cadastrado.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordrecovery' and itm.name_lower = 'emailnotregistered'
   and itm.text = 'O e-mail informado não está cadastrado.';
update ui_items itm set text = 'Recupera&ccedil;&atilde;o de Senha'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordrecovery' and itm.name_lower = 'formtitle'
   and itm.text = 'Recuperação de Senha';
update ui_items itm set text = 'Informe seu e-mail cadastrado.<br><br>Voc&ecirc; receber&aacute; um link de recupera&ccedil;&atilde;o de senha &mdash;&nbsp;abra&#8209;o e siga as instru&ccedil;&otilde;es para criar uma nova senha.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordrecovery' and itm.name_lower = 'msginfo'
   and itm.text = 'Informe seu e-mail cadastrado.<br><br>Você receberá um link de recuperação de senha &mdash;&nbsp;abra&#8209;o e siga as instruções para criar uma nova senha.';
update ui_items itm set text = 'Houve uma falha na recupera&ccedil;&atilde;o de informa&ccedil;&otilde;es externas. Por favor, tente mais tarde.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordrecovery' and itm.name_lower = 'noexternalip'
   and itm.text = 'Houve uma falha na recuperação de informações externas. Por favor, tente mais tarde.';
update ui_items itm set text = 'Recupera&ccedil;&atilde;o de senha'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordrecovery' and itm.name_lower = 'pagetitle'
   and itm.text = 'Recuperação de senha';
update ui_items itm set text = 'O token de recupera&ccedil;&atilde;o n&atilde;o foi reconhecido ou n&atilde;o existe.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'passwordreset' and itm.name_lower = 'invalidtoken'
   and itm.text = 'O token de recuperação não foi reconhecido ou não existe.';
update ui_items itm set text = 'O arquivo selecionado n&atilde;o foi encontrado.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivedfilesmgmt' and itm.name_lower = 'filenotfound'
   and itm.text = 'O arquivo selecionado não foi encontrado.';
update ui_items itm set text = 'O registro selecionado n&atilde;o foi encontrado.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivedfilesmgmt' and itm.name_lower = 'norecord'
   and itm.text = 'O registro selecionado não foi encontrado.';
update ui_items itm set text = 'Sem usu&aacute;rios'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivedfilesmgmt' and itm.name_lower = 'nousers'
   and itm.text = 'Sem usuários';
update ui_items itm set text = 'Selecione um usu&aacute;rio'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivedfilesmgmt' and itm.name_lower = 'selectuser'
   and itm.text = 'Selecione um usuário';
update ui_items itm set text = 'Enviar Arquivo para Valida&ccedil;&atilde;o'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'formtitle'
   and itm.text = 'Enviar Arquivo para Validação';
update ui_items itm set text = 'O envio de arquivos s&oacute; ser&aacute; poss&iacute;vel ap&oacute;s a atribui&ccedil;&atilde;o de um Setor Estrat&eacute;gico a voc&ecirc;.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'nosepassigned'
   and itm.text = 'O envio de arquivos só será possível após a atribuição de um Setor Estratégico a você.';
update ui_items itm set text = 'Valida&ccedil;&atilde;o de Arquivos'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'pagetitle'
   and itm.text = 'Validação de Arquivos';
update ui_items itm set text = '(selecione uma op&ccedil;&atilde;o)'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'placeholderoption'
   and itm.text = '(selecione uma opção)';
update ui_items itm set text = 'O arquivo enviado n&atilde;o foi reconhecido <code>[{0}]</code>. Por favor, envie um arquivo ZIP.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'receivefileadmit_bad_content_type'
   and itm.text = 'O arquivo enviado não foi reconhecido <code>[{0}]</code>. Por favor, envie um arquivo ZIP.';
update ui_items itm set text = '<p>Houve um error ao tentar baixar o arquivo ''{1}'' da nuvem [<code>C&oacute;digo {0}</code>].</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'receivefileadmit_bad_dl'
   and itm.text = '<p>Houve um error ao tentar baixar o arquivo ''{1}'' da nuvem [<code>Código {0}</code>].</p>';
update ui_items itm set text = 'O Setor Estrat&eacute;gico "{1}" n&atilde;o foi localizado. Por favor, entre em contato com o suporte e informe o [<code>C&oacute;digo {1}</code>].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'receivefileadmit_bad_sep'
   and itm.text = 'O Setor Estratégico "{1}" não foi localizado. Por favor, entre em contato com o suporte e informe o [<code>C&oacute;digo {1}</code>].';
update ui_items itm set text = 'O <i>link</i> fornecido n&atilde;o est&aacute; no formato esperado.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'receivefileadmit_bad_url'
   and itm.text = 'O <i>link</i> fornecido não está no formato esperado.';
update ui_items itm set text = '<p>Somente informe um dos campos: o nome do arquivo local <b>ou</b> o endere&ccedil;o da nuvem</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'receivefileadmit_both'
   and itm.text = '<p>Somente informe um dos campos: o nome do arquivo local <b>ou</b> o endereço da nuvem</p>';
update ui_items itm set text = '<p>O arquivo est&aacute; vazio ou n&atilde;o tem nome [<code>C&oacute;digo {0}</code>].</p><p>Por favor, corrija e envie novamente.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'receivefileadmit_empty'
   and itm.text = '<p>O arquivo está vazio ou não tem nome [<code>Código {0}</code>].</p><p>Por favor, corrija e envie novamente.</p>';
update ui_items itm set text = 'Informe um dos campos: o nome do arquivo local <b>ou</b> o <i>link</i> na nuvem, para prosseguir com a valida&ccedil;&atilde;o.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'receivefileadmit_none'
   and itm.text = 'Informe um dos campos: o nome do arquivo local <b>ou</b> o <i>link</i> na nuvem, para prosseguir com a validação.';
update ui_items itm set text = 'J&aacute; existe uma valida&ccedil;&atilde;o sua em andamento. Aguarde {1} minutos antes de enviar outro arquivo.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'receivefileadmit_wait'
   and itm.text = 'Já existe uma validação sua em andamento. Aguarde {1} minutos antes de enviar outro arquivo.';
update ui_items itm set text = 'N&atilde;o foi poss&iacute;vel validar o arquivo submetido devido a um erro ocorrido durante seu processamento.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'receivefileexception'
   and itm.text = 'Não foi possível validar o arquivo submetido devido a um erro ocorrido durante seu processamento.';
update ui_items itm set text = '<p>Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao validar o arquivo enviado.</p><p>Por favor, informe o texto abaixo.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'receivefilesubmit_error'
   and itm.text = '<p>Ocorreu um erro [<code>Código {0}</code>] ao validar o arquivo enviado.</p><p>Por favor, informe o texto abaixo.</p>';
update ui_items itm set text = '<p>O arquivo recebido j&aacute; foi validado, mas houve um erro [<code>C&oacute;digo {0}</code>] ao enviar-lhe um e-mail com o resultado.</p><p>Entraremos em contato em breve. Obrigado por sua compreens&atilde;o.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'uploadfileemail_failed'
   and itm.text = '<p>O arquivo recebido já foi validado, mas houve um erro [<code>Código {0}</code>] ao enviar-lhe um e-mail com o resultado.</p><p>Entraremos em contato em breve. Obrigado por sua compreensão.</p>';
update ui_items itm set text = '<p>Ocorreu um erro ao processar o arquivo [C&oacute;digo {0}].</p><p>Por favor, informe o texto abaixo.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'uploadfileerror'
   and itm.text = '<p>Ocorreu um erro ao processar o arquivo [Código {0}].</p><p>Por favor, informe o texto abaixo.</p>';
update ui_items itm set text = '<p>O arquivo com protocolo n&uacute;mero <code>{0}</code> foi&nbsp;processado. Um e-mail para <b>{1}</b> foi enviado com os resultados.</p><p>Muito obrigado.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'uploadfilesuccess'
   and itm.text = '<p>O arquivo com protocolo número <code>{0}</code> foi processado. Um e-mail para <b>{1}</b> foi enviado com os resultados.</p><p>Muito obrigado.</p>';
update ui_items itm set text = 'N&atilde;o foi poss&iacute;vel descompactar o arquivo  [erro {0}], por favor verifique.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'uploadfilezip_corrupted'
   and itm.text = 'Não foi possível descompactar o arquivo  [erro {0}], por favor verifique.';
update ui_items itm set text = 'O arquivo n&atilde;o foi reconhecido com um arquivo zip [erro {0}], por favor verifique.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'uploadfilezip_unknown'
   and itm.text = 'O arquivo não foi reconhecido com um arquivo zip [erro {0}], por favor verifique.';
update ui_items itm set text = 'Ou forne&ccedil;a um link'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'receivefile' and itm.name_lower = 'urllabel'
   and itm.text = 'Ou forneça um link';
update ui_items itm set text = 'Usu&aacute;rio cadastrado, por favor fa&ccedil;a o '
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'register' and itm.name_lower = 'endofregister'
   and itm.text = 'Usuário cadastrado, por favor faça o ';
update ui_items itm set text = 'Houve uma falha no processo do registro, por favor contate a equipe [<code>C&oacute;digo {0}</code>].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'register' and itm.name_lower = 'registerexception'
   and itm.text = 'Houve uma falha no processo do registro, por favor contate a equipe [<code>Código {0}</code>].';
update ui_items itm set text = 'Bem-vindo &agrave; Canoa!'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'register' and itm.name_lower = 'subject'
   and itm.text = 'Bem-vindo à Canoa!';
update ui_items itm set text = 'Nome de usu&aacute;rio'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'register' and itm.name_lower = 'userlabel'
   and itm.text = 'Nome de usuário';
update ui_items itm set text = 'N&atilde;o foi poss&iacute;vel validar o arquivo submetido devido a um erro ocorrido durante seu processamento.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'revalidatefile' and itm.name_lower = 'receivefileexception'
   and itm.text = 'Não foi possível validar o arquivo submetido devido a um erro ocorrido durante seu processamento.';
update ui_items itm set text = '<p>Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao validar o arquivo enviado.</p><p>Por favor, informe o texto abaixo.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'revalidatefile' and itm.name_lower = 'receivefilesubmit_error'
   and itm.text = '<p>Ocorreu um erro [<code>Código {0}</code>] ao validar o arquivo enviado.</p><p>Por favor, informe o texto abaixo.</p>';
update ui_items itm set text = '<p>O arquivo recebido j&aacute; foi validado, mas houve um erro [<code>C&oacute;digo {0}</code>] ao enviar-lhe um e-mail com o resultado.</p><p>Entraremos em contato em breve. Obrigado por sua compreens&atilde;o.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'revalidatefile' and itm.name_lower = 'uploadfileemail_failed'
   and itm.text = '<p>O arquivo recebido já foi validado, mas houve um erro [<code>Código {0}</code>] ao enviar-lhe um e-mail com o resultado.</p><p>Entraremos em contato em breve. Obrigado por sua compreensão.</p>';
update ui_items itm set text = '<p>Ocorreu um erro ao processar o arquivo [C&oacute;digo {0}].</p><p>Por favor, informe o texto abaixo.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'revalidatefile' and itm.name_lower = 'uploadfileerror'
   and itm.text = '<p>Ocorreu um erro ao processar o arquivo [Código {0}].</p><p>Por favor, informe o texto abaixo.</p>';
update ui_items itm set text = 'N&atilde;o foi poss&iacute;vel descompactar o arquivo  [erro {0}], por favor verifique.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'revalidatefile' and itm.name_lower = 'uploadfilezip_corrupted'
   and itm.text = 'Não foi possível descompactar o arquivo  [erro {0}], por favor verifique.';
update ui_items itm set text = 'O arquivo n&atilde;o foi reconhecido com um arquivo zip [erro {0}], por favor verifique.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'revalidatefile' and itm.name_lower = 'uploadfilezip_unknown'
   and itm.text = 'O arquivo não foi reconhecido com um arquivo zip [erro {0}], por favor verifique.';
update ui_items itm set text = 'Ocorreu um erro [<code>C&oacute;digo {0}</code>] durante a exporta&ccedil;&atilde;o dos esquemas para o banco de dados.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmexportdb' and itm.name_lower = 'msgfatal'
   and itm.text = 'Ocorreu um erro [<code>Código {0}</code>] durante a exportação dos esquemas para o banco de dados.';
update ui_items itm set text = 'Ordem dos Setores Estrat&eacute;gicos'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmexportuisave' and itm.name_lower = 'formtitle'
   and itm.text = 'Ordem dos Setores Estratégicos';
update ui_items itm set text = 'Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao salvar o arranjo.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmexportuisave' and itm.name_lower = 'msgfatal'
   and itm.text = 'Ocorreu um erro [<code>Código {0}</code>] ao salvar o arranjo.';
update ui_items itm set text = 'O arranjo dos Setores Estrat&eacute;gicos foi salvo com successo.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmexportuisave' and itm.name_lower = 'msgsuccess'
   and itm.text = 'O arranjo dos Setores Estratégicos foi salvo com successo.';
update ui_items itm set text = 'Exporta&ccedil;&atilde;o dos Esquemas e Arranjo dos Setores Estrat&eacute;gicos'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmexportuishow' and itm.name_lower = 'formtitle'
   and itm.text = 'Exporta&ccedil;&atilde;o dos Esquemas e Arranjo dos Setores Estratégicos';
update ui_items itm set text = '{"id":"","name":"Nome", "color":"Cor","visible":"Vis&iacute;vel", "sep_v2t":"SEPs (vis&iacute;vel/total)" }'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmgrid' and itm.name_lower = 'colmetainfo'
   and itm.text = '{"id":"","name":"Nome", "color":"Cor","visible":"Visível", "sep_v2t":"SEPs (visível/total)" }';
update ui_items itm set text = 'Edi&ccedil;&atilde;o de Esquema'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmnewedit' and itm.name_lower = 'formtitleedit'
   and itm.text = 'Edição de Esquema';
update ui_items itm set text = 'Inser&ccedil;&atilde;o de Esquema'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmnewedit' and itm.name_lower = 'formtitlenew'
   and itm.text = 'Inserção de Esquema';
update ui_items itm set text = 'Apenas letras (sem espa&ccedil;o) e underline s&atilde;o permitidos.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmnewedit' and itm.name_lower = 'nameerrorhint'
   and itm.text = 'Apenas letras (sem espaço) e underline são permitidos.';
update ui_items itm set text = 'Ocorreu um erro [<code>C&oacute;digo {1}</code>] ao processar a solicita&ccedil;&atilde;o para o Esquema <b>''{0}''</b>.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmnewedit' and itm.name_lower = 'scmeditexception'
   and itm.text = 'Ocorreu um erro [<code>C&oacute;digo {1}</code>] ao processar a solicitação para o Esquema <b>''{0}''</b>.';
update ui_items itm set text = 'N&atilde;o foi encontrado o Esquema selecionado.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmnewedit' and itm.name_lower = 'scmeditnotfound'
   and itm.text = 'Não foi encontrado o Esquema selecionado.';
update ui_items itm set text = 'Vis&iacute;vel'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'scmnewedit' and itm.name_lower = 'visiblelabel'
   and itm.text = 'Visível';
update ui_items itm set text = 'O e-mail infomado j&aacute; foi cadastrado'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'emailalreadyregistered'
   and itm.text = 'O e-mail infomado já foi cadastrado';
update ui_items itm set text = 'N&atilde;o foi poss&iacute;vel enviar o e-mail devido a um erro, [<code>C&oacute;digo {0}</code>], ocorrido durante o processamento.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'emailsentexception'
   and itm.text = 'Não foi possível enviar o e-mail devido a um erro, [<code>Código {0}</code>], ocorrido durante o processamento.';
update ui_items itm set text = 'Houve uma falha no processo de gerar o token ou enviar o e-mail para recupera&ccedil;&atilde;o de senha [<code>C&oacute;digo {0}</code>].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'errorpasswordrecovery'
   and itm.text = 'Houve uma falha no processo de gerar o token ou enviar o e-mail para recuperação de senha [<code>Código {0}</code>].';
update ui_items itm set text = 'Ocorreu um erro ao montar a grade, impossibilitando sua exibi&ccedil;&atilde;o. Caso necess&aacute;rio, informe o [<code>C&oacute;digo {0}</code>] ao suporte t&eacute;cnico.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'gridexception'
   and itm.text = 'Ocorreu um erro ao montar a grade, impossibilitando sua exibição. Caso necessário, informe o [<code>C&oacute;digo {0}</code>] ao suporte técnico.';
update ui_items itm set text = 'A senha n&atilde;o est&aacute; dentro do intervalo de comprimento esperado [{0}, {1}].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'invalidpasswordlength'
   and itm.text = 'A senha não está dentro do intervalo de comprimento esperado [{0}, {1}].';
update ui_items itm set text = 'O nome do usu&aacute;rio n&atilde;o est&aacute; dentro do intervalo de comprimento esperado [{0}, {1}].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'invalidusername'
   and itm.text = 'O nome do usuário não está dentro do intervalo de comprimento esperado [{0}, {1}].';
update ui_items itm set text = '<b>{0}</b><br><small>A mensagem com a chave <code>{1}</code> n&atilde;o foi encontrada em&nbsp;&sect;&nbsp;{2}.</small>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'keynotfound'
   and itm.text = '<b>{0}</b><br><small>A mensagem com a chave <code>{1}</code> não foi encontrada em&nbsp;&sect;&nbsp;{2}.</small>';
update ui_items itm set text = 'A mensagem ''{0}'' n&atilde;o foi encontrada [{1}].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'messagenotfound'
   and itm.text = 'A mensagem ''{0}'' não foi encontrada [{1}].';
update ui_items itm set text = 'Por favor, valide o e-mail cadastrado usando a op&ccedil;&atilde;o &lsquo;Verifica endere&ccedil;o de e-mail&rsquo; no menu do usu&aacute;rio.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'msgverifyemail'
   and itm.text = 'Por favor, valide o e-mail cadastrado usando a opção ‘Verifica endereço de e-mail’ no menu do usuário.';
update ui_items itm set text = '<p>Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao validar o arquivo enviado.</p><p>Por favor, informe o texto abaixo.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'receivefilesubmit_error'
   and itm.text = '<p>Ocorreu um erro [<code>Código {0}</code>] ao validar o arquivo enviado.</p><p>Por favor, informe o texto abaixo.</p>';
update ui_items itm set text = 'A chave de seguran&ccedil;a expirou ou foi modificada. Voc&ecirc; foi desconectado do aplicativo. Por favor, fa&ccedil;a login para continuar.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'seckeyviolation'
   and itm.text = 'A chave de segurança expirou ou foi modificada. Você foi desconectado do aplicativo. Por favor, faça login para continuar.';
update ui_items itm set text = 'Ocorreu o erro [<code>c&oacute;digo {1}</code>] ao processar o modelo [{0}].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'templateprocessingexception'
   and itm.text = 'Ocorreu o erro [<code>código {1}</code>] ao processar o modelo [{0}].';
update ui_items itm set text = '<p>O arquivo deve estar no formato zip e ter extens&atilde;o .zip [<code>C&oacute;digo {0}</code>].</p><p>Por favor, corrija e envie novamente.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'uploadfilecheck_zip'
   and itm.text = '<p>O arquivo deve estar no formato zip e ter extensão .zip [<code>Código {0}</code>].</p><p>Por favor, corrija e envie novamente.</p>';
update ui_items itm set text = 'O nome de usu&aacute;rio informado j&aacute; est&aacute; cadastrado'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secerror' and itm.name_lower = 'useralreadyregistered'
   and itm.text = 'O nome de usuário informado já está cadastrado';
update ui_items itm set text = '<p>O arquivo com protocolo n&uacute;mero <code>{0}</code> foi&nbsp;processado. Um e-mail para <b>{1}</b> foi enviado com os resultados.</p><p>Muito obrigado.</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'secsuccess' and itm.name_lower = 'uploadfilesuccess'
   and itm.text = '<p>O arquivo com protocolo número <code>{0}</code> foi processado. Um e-mail para <b>{1}</b> foi enviado com os resultados.</p><p>Muito obrigado.</p>';
update ui_items itm set text = 'Especifica&ccedil;&atilde;o de requisitos e formatos para entrega de setores estrat&eacute;gicos'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sectorspecifications' and itm.name_lower = 'formtitle'
   and itm.text = 'Especificação de requisitos e formatos para entrega de setores estratégicos';
update ui_items itm set text = 'Requisitos e formatos de setores estrat&eacute;gicos'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sectorspecifications' and itm.name_lower = 'pagetitle'
   and itm.text = 'Requisitos e formatos de setores estratégicos';
update ui_items itm set text = 'N&atilde;o foi poss&iacute;vel confirmar o token enviado devido a um erro, [<code>C&oacute;digo {0}</code>], ocorrido durante o processamento.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sendtokenandverify' and itm.name_lower = 'emailtokenexception'
   and itm.text = 'Não foi possível confirmar o token enviado devido a um erro, [<code>C&oacute;digo {0}</code>], ocorrido durante o processamento.';
update ui_items itm set text = 'Copie o <i>token</i> de seis d&iacute;gitos do e-mail e cole-o abaixo.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sendtokenandverify' and itm.name_lower = 'msginfo'
   and itm.text = 'Copie o <i>token</i> de seis dígitos do e-mail e cole-o abaixo.';
update ui_items itm set text = '{"id":"","icon_file_name":"", "scm_name":"Esquema","name":"Setor Estrat&eacute;gico", "user_curr":"Gestor", "spd_name":"Arquivo Espacial", "visible":"Vis&iacute;vel" }'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepgrid' and itm.name_lower = 'colmetainfo'
   and itm.text = '{"id":"","icon_file_name":"", "scm_name":"Esquema","name":"Setor Estratégico", "user_curr":"Gestor", "spd_name":"Arquivo Espacial", "visible":"Visível" }';
update ui_items itm set text = '{"id":"","user_curr":"","icon_file_name":"","fullname":"Esquema/SEP","user_new":"Gestor","assigned_at":"Atribu&iacute;do", "visible": "Vis&iacute;vel"}'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'colmetainfo'
   and itm.text = '{"id":"","user_curr":"","icon_file_name":"","fullname":"Esquema/SEP","user_new":"Gestor","assigned_at":"Atribuído", "visible": "Visível"}';
update ui_items itm set text = 'N&atilde;o foi poss&iacute;vel enviar e-mail para os usu&aacute;rios do processo <code>{0}</code>, [<code>C&oacute;digo {1}</code>].<br><br>Error: {2}].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'emailexception'
   and itm.text = 'Não foi poss&iacute;vel enviar e-mail para os usuários do processo <code>{0}</code>, [<code>C&oacute;digo {1}</code>].<br><br>Error: {2}].';
update ui_items itm set text = 'Prezado {0},<br><br>A partir desta data, o Setor Estrat&eacute;gico ''{1}'' n&atilde;o est&aacute; mais a seu cuidado.<br><br><i>Equipe Canoa</i>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'emailremoved'
   and itm.text = 'Prezado {0},<br><br>A partir desta data, o Setor Estratégico ''{1}'' não está mais a seu cuidado.<br><br><i>Equipe Canoa</i>';
update ui_items itm set text = 'Prezado {0},<br><br>Nesta data, o Setor Estrat&eacute;gico ''{1}'' foi atribu&iacute;do para voc&ecirc;.<br><br><i>Equipe Canoa</i>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'emailsetnew'
   and itm.text = 'Prezado {0},<br><br>Nesta data, o Setor Estratégico ''{1}'' foi atribuído para você.<br><br><i>Equipe Canoa</i>';
update ui_items itm set text = 'O e-mail n&atilde;o foi enviado, nenhum erro foi gerado.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'emailsilenterror'
   and itm.text = 'O e-mail não foi enviado, nenhum erro foi gerado.';
update ui_items itm set text = 'Novidades sobre o seu Setor Estrat&eacute;gico em Canoa'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'emailsubject'
   and itm.text = 'Novidades sobre o seu Setor Estratégico em Canoa';
update ui_items itm set text = 'Gest&atilde;o de Setores Estrat&eacute;gicos'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'formtitle'
   and itm.text = 'Gestão de Setores Estrat&eacute;gicos';
update ui_items itm set text = 'Para designar um gestor a um Setor Estrat&eacute;gico, selecione o nome na lista que aparece ap&oacute;s o duplo clique. Para remov&ecirc;-lo, escolha a op&ccedil;&atilde;o <span class="code-text">(nenhum)</span>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'msginfo -- dont show'
   and itm.text = 'Para designar um gestor a um Setor Estratégico, selecione o nome na lista que aparece após o duplo clique. Para removê-lo, escolha a opção <span class="code-text">(nenhum)</span>';
update ui_items itm set text = 'Gest&atilde;o de SE'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'pagetitle'
   and itm.text = 'Gestão de SE';
update ui_items itm set text = 'Ocorreu um erro enquanto guardava as modifica&ccedil;&otilde;es. Se o erro persistir, por favor contate a equipe e informe o [<code>C&oacute;digo {0}</code>].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'saveerror'
   and itm.text = 'Ocorreu um erro enquanto guardava as modificações. Se o erro persistir, por favor contate a equipe e informe o [<code>C&oacute;digo {0}</code>].';
update ui_items itm set text = 'N&atilde;o foi poss&iacute;vel preparar os dados,[<code>C&oacute;digo {1}</code>].<br> Error: [{1}].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'taskprepare'
   and itm.text = 'Não foi possível preparar os dados,[<code>Código {1}</code>].<br> Error: [{1}].';
update ui_items itm set text = 'N&atilde;o foi poss&iacute;vel concluir as tarefas, [<code>C&oacute;digo {1}</code>].<br>Error: [{1}].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'taskserror'
   and itm.text = 'Não foi poss&iacute;vel concluir as tarefas, [<code>C&oacute;digo {1}</code>].<br>Error: [{1}].';
update ui_items itm set text = '{0} remo&ccedil;&otilde;es e {1} atribui&ccedil;&otilde;es foram realizadas.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt' and itm.name_lower = 'taskssuccess'
   and itm.text = '{0} remoções e {1} atribuições foram realizadas.';
update ui_items itm set text = 'Prezado {0},<br><br>A partir desta data, o Setor Estrat&eacute;gico ''{1}'' est&aacute; sob seus cuidados no lugar do SE ''{2}''.<br><br><i>Equipe Canoa</i>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'emailchanged'
   and itm.text = 'Prezado {0},<br><br>A partir desta data, o Setor Estratégico ''{1}'' está sob seus cuidados no lugar do SE ''{2}''.<br><br><i>Equipe Canoa</i>';
update ui_items itm set text = 'O e-mail n&atilde;o foi enviado, nenhum erro foi gerado.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'emailerror'
   and itm.text = 'O e-mail não foi enviado, nenhum erro foi gerado.';
update ui_items itm set text = 'Prezado {0},<br><br>A partir desta data, o Setor Estrat&eacute;gico ''{1}'' n&atilde;o est&aacute; mais a seu cuidado.<br><br><i>Equipe Canoa</i>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'emailremoved'
   and itm.text = 'Prezado {0},<br><br>A partir desta data, o Setor Estratégico ''{1}'' não está mais a seu cuidado.<br><br><i>Equipe Canoa</i>';
update ui_items itm set text = 'Prezado {0},<br><br>Nesta data, o Setor Estrat&eacute;gico ''{1}'' foi atribu&iacute;do para voc&ecirc;.<br><br><i>Equipe Canoa</i>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'emailsetnew'
   and itm.text = 'Prezado {0},<br><br>Nesta data, o Setor Estratégico ''{1}'' foi atribuído para você.<br><br><i>Equipe Canoa</i>';
update ui_items itm set text = 'Novidades sobre o seu Setor Estrat&eacute;gico em Canoa'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'emailsubject'
   and itm.text = 'Novidades sobre o seu Setor Estratégico em Canoa';
update ui_items itm set text = 'OLD Gest&atilde;o de Setores Estrat&eacute;gicos'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'formtitle'
   and itm.text = 'OLD Gestão de Setores Estrat&eacute;gicos';
update ui_items itm set text = E'Para atribuir um SEP, selecione um da lista <b>''Novo Sector Estrat&eacute;gico''</b>.\r\nDa lista, use o item <samp>(remover)</samp> para cancelar a atribui&ccedil;&atilde;o.\r\nPara criar um novo SEP, use o bot&atilde;o [Adicionar] e insira o <samp class="text-nowrap">esquema/sep</samp></b> desejado.\r\nPara alter&aacute;-lo, use [Editar].\r\n'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'msginfo'
   and itm.text = E'Para atribuir um SEP, selecione um da lista <b>''Novo Sector Estratégico''</b>.\r\nDa lista, use o item <samp>(remover)</samp> para cancelar a atribuição.\r\nPara criar um novo SEP, use o botão [Adicionar] e insira o <samp class="text-nowrap">esquema/sep</samp></b> desejado.\r\nPara alterá-lo, use [Editar].\r\n';
update ui_items itm set text = 'Gest&atilde;o de SE'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'pagetitle'
   and itm.text = 'Gestão de SE';
update ui_items itm set text = 'Ocorreu um erro enquanto guardava as modifica&ccedil;&otilde;es. Se o erro persistir, por favor contate a equipe e informe o [<code>C&oacute;digo {0}</code>].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'saveerror'
   and itm.text = 'Ocorreu um erro enquanto guardava as modificações. Se o erro persistir, por favor contate a equipe e informe o [<code>C&oacute;digo {0}</code>].';
update ui_items itm set text = '<p>N&atilde;o foi poss&iacute;vel preparar os dados, erro [<code>C&oacute;digo {0}</code>].</p><p>Error: [{1}].</p>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'taskprepare'
   and itm.text = '<p>Não foi possível preparar os dados, erro [<code>C&oacute;digo {0}</code>].</p><p>Error: [{1}].</p>';
update ui_items itm set text = 'N&atilde;o foi poss&iacute;vel concluir as tarefas [<code>C&oacute;digo {1}</code>]. Error: [{1}].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'taskserror'
   and itm.text = 'Não foi possível concluir as tarefas [<code>Código {1}</code>]. Error: [{1}].';
update ui_items itm set text = '{0} remo&ccedil;&otilde;es e {1} atribui&ccedil;&otilde;es foram realizadas.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepmgmt_v1' and itm.name_lower = 'taskssuccess'
   and itm.text = '{0} remoções e {1} atribuições foram realizadas.';
update ui_items itm set text = 'Nenhuma altera&ccedil;&atilde;o detectada.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'dataunmodified'
   and itm.text = 'Nenhuma alteração detectada.';
update ui_items itm set text = 'Descri&ccedil;&atilde;o <small>(aparecer&aacute; embaixo do &iacute;cone, pode ter HTML)</small>'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'descriptionlabel'
   and itm.text = 'Descri&ccedil;&atilde;o <small>(aparecerá embaixo do ícone, pode ter HTML)</small>';
update ui_items itm set text = 'Edi&ccedil;&atilde;o de Setor Estrat&eacute;gico'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'formtitleedit'
   and itm.text = 'Edição de Setor Estrat&eacute;gico';
update ui_items itm set text = 'Inser&ccedil;&atilde;o de Setor Estrat&eacute;gico'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'formtitlenew'
   and itm.text = 'Inserção de Setor Estrat&eacute;gico';
update ui_items itm set text = 'Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao processar a solicita&ccedil;&atilde;o para o Setor Estrat&eacute;gico <b>''{1}''</b>.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'sepeditexception'
   and itm.text = 'Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao processar a solicitação para o Setor Estrat&eacute;gico <b>''{1}''</b>.';
update ui_items itm set text = 'N&atilde;o foi encontrado nenhum Setor Estrat&eacute;gico a seu cuidado.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'sepeditnotfound'
   and itm.text = 'Não foi encontrado nenhum Setor Estratégico a seu cuidado.';
update ui_items itm set text = 'Ocorreu um erro ao atualizar os dados do Setor Estrat&eacute;gico ''{0}''.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'sepfailededit'
   and itm.text = 'Ocorreu um erro ao atualizar os dados do Setor Estratégico ''{0}''.';
update ui_items itm set text = 'Ocorreu um erro ao inserir os dados do novo Setor Estrat&eacute;gico ''{0}''.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'sepfailednew'
   and itm.text = 'Ocorreu um erro ao inserir os dados do novo Setor Estratégico ''{0}''.';
update ui_items itm set text = 'O &iacute;cone informado j&aacute; est&aacute; em uso pelo Setor Estrat&eacute;gico ''{0}''.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'sepiconrepeated'
   and itm.text = 'O ícone informado já está em uso pelo Setor Estratégico ''{0}''.';
update ui_items itm set text = 'O formato requerido para o arquivo de &iacute;cone &eacute; {0}, desconformidade ''{1}'', c&oacute;digo {2}.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'sepinvalidformat'
   and itm.text = 'O formato requerido para o arquivo de ícone é {0}, desconformidade ''{1}'', código {2}.';
update ui_items itm set text = 'Os dados do Setor Estrat&eacute;gico <b>''{0}''</b> foram atualizados com sucesso.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'sepsuccessedit'
   and itm.text = 'Os dados do Setor Estratégico <b>''{0}''</b> foram atualizados com sucesso.';
update ui_items itm set text = 'O novo Setor Estrat&eacute;gico <b>''{0}''</b> foi salvo com sucesso.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'sepsuccessnew'
   and itm.text = 'O novo Setor Estratégico <b>''{0}''</b> foi salvo com sucesso.';
update ui_items itm set text = 'Vis&iacute;vel'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'sepnewedit' and itm.name_lower = 'visiblelabel'
   and itm.text = 'Visível';
update ui_items itm set text = '{"id": "", "spd_name": "Nome", "layer_name": "Camada", "layer_crs": "SRC", "layer_health": "Qualidade","features_count": "Fei&ccedil;&otilde;es", "attributes": "Atributos"}'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'spdgrid' and itm.name_lower = 'colmetainfo'
   and itm.text = '{"id": "", "spd_name": "Nome", "layer_name": "Camada", "layer_crs": "SRC", "layer_health": "Qualidade","features_count": "Feições", "attributes": "Atributos"}';
update ui_items itm set text = 'O arquivo subido j&aacute; est&aacute; registrado no sistema. Se precisar de aux&iacute;lio, entre em contato com o suporte.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'spdnewedit' and itm.name_lower = 'errorfileexists'
   and itm.text = 'O arquivo subido j&aacute; está registrado no sistema. Se precisar de auxílio, entre em contato com o suporte.';
update ui_items itm set text = 'J&aacute; existe um registro cadastrado com o nome &ldquo;{0}&rdquo;. Por favor, informe outro.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'spdnewedit' and itm.name_lower = 'errornameexists'
   and itm.text = 'Já existe um registro cadastrado com o nome “{0}”. Por favor, informe outro.';
update ui_items itm set text = 'O arquivo de dados espaciais [{0}] n&atilde;o foi encontrado [<code>C&oacute;digo {1}</code>].'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'spdnewedit' and itm.name_lower = 'spdeditfilenotfound'
   and itm.text = 'O arquivo de dados espaciais [{0}] não foi encontrado [<code>C&oacute;digo {1}</code>].';
update ui_items itm set text = 'N&atilde;o foi encontrado o registro dos Dados Espaciais selecionado.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'spdnewedit' and itm.name_lower = 'spdeditnotfound'
   and itm.text = 'Não foi encontrado o registro dos Dados Espaciais selecionado.';
update ui_items itm set text = 'A inser&ccedil;&atilde;o do arquivo foi bem-sucedida. Agora verifique os atributos da camada.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'spdnewedit' and itm.name_lower = 'spdinsertsuccess'
   and itm.text = 'A inserção do arquivo foi bem-sucedida. Agora verifique os atributos da camada.';
update ui_items itm set text = 'A inser&ccedil;&atilde;o do arquivo foi bem-sucedida. Os seguintes campos n&atilde;o foram encontrados: <code>{0}</code>. Por favor, revise esses atributos.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'spdnewedit' and itm.name_lower = 'spdinsertsuccessfields'
   and itm.text = 'A inserção do arquivo foi bem-sucedida. Os seguintes campos não foram encontrados: <code>{0}</code>. Por favor, revise esses atributos.';
update ui_items itm set text = 'Deseja receber um e-mail no endere&ccedil;o cadastrado com o token num&eacute;rico de verifica&ccedil;&atilde;o?'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'verifysenttoken' and itm.name_lower = 'acceptemail'
   and itm.text = 'Deseja receber um e-mail no endereço cadastrado com o token num&eacute;rico de verifica&ccedil;&atilde;o?';
update ui_items itm set text = 'Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao comprovar token, impedindo a verifica&ccedil;&atilde;o do seu endere&ccedil;o de e-mail.'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'verifysenttoken' and itm.name_lower = 'msgfatal'
   and itm.text = 'Ocorreu um erro [<code>C&oacute;digo {0}</code>] ao comprovar token, impedindo a verificação do seu endereço de e-mail.';
update ui_items itm set text = 'Insira no campo abaixo o <i>token</i> de seis d&iacute;gitos enviado por e-mail {0} (v&aacute;lido por {1} horas).'
  from ui_sections sec where sec.id = itm.id_section and sec.name_lower = 'verifysenttoken' and itm.name_lower = 'msginfo'
   and itm.text = 'Insira no campo abaixo o <i>token</i> de seis dígitos enviado por e-mail {0} (v&aacute;lido por {1} horas).';

-- ============================================================================
-- db_updates: one row per run of this script (table created by hand, 2026-11-12).
-- With each deploy: bump `canoa.app_version` at the top, and last_change (date of the newest section above) here.
-- ============================================================================

insert into db_updates (app_version, last_change, notes)
values (current_setting('canoa.app_version'), '2026-12-01',
        'aboutApp link named data_validate; appMenu: the main menu strings (51 rows), menuHeaders deleted; 134 texts to HTML entities');

commit;

-- ============================================================================
-- check, after the commit: the newest db_updates row must be this run's. When the transaction failed
-- (rolled back), the row is missing and this says so -- if the client still runs it after the error.
-- ============================================================================

do $$
declare
  expected constant text := current_setting('canoa.app_version');
  found text;
  found_at timestamptz;
begin
  select app_version, applied_at into found, found_at from db_updates order by id desc limit 1;
  -- recent too: an older row of the same version (a former run) must not pass for this one
  if found is distinct from expected or found_at < now() - interval '10 minutes' then
    raise exception 'update_canoa.sql: ERROR newest db_updates row is [%] from [%], expected [%] from now. The update was NOT applied (rollback).',
                    found, found_at, expected;
  end if;
  raise notice 'SUCCESS update_canoa.sql applied: schema [%] version [%], db_updates.app_version [%]', current_schema(),
               (select number from db_version order by id desc limit 1), found;
end $$;

-- eof
