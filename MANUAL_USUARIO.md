# Manual do Usuário - Sistema de Gestão de Orfanatos

## 📖 Índice

1. [Introdução](#introdução)
2. [Primeiros Passos](#primeiros-passos)
3. [Gestão de Crianças](#gestão-de-crianças)
4. [Movimentos de Entrada e Saída](#movimentos-de-entrada-e-saída)
5. [Gestão de Responsáveis e Visitantes](#gestão-de-responsáveis-e-visitantes)
6. [Relatórios e Alertas](#relatórios-e-alertas)
7. [Configurações e Administração](#configurações-e-administração)
8. [Perguntas Frequentes](#perguntas-frequentes)

## 🚀 Introdução

O Sistema de Gestão de Orfanatos foi desenvolvido para facilitar o trabalho diário das instituições de acolhimento, oferecendo uma plataforma completa para gerenciar informações de crianças, responsáveis, visitas e gerar relatórios importantes.

### Níveis de Acesso

O sistema possui três níveis de acesso com diferentes permissões:

#### 👑 Administrador
- Acesso completo a todas as funcionalidades
- Gerenciamento de usuários
- Configurações do sistema
- Relatórios completos
- Logs de auditoria

#### 👨‍💼 Gestor
- Gestão de crianças (criar, editar, visualizar)
- Confirmação de movimentos
- Aprovação de responsáveis
- Relatórios operacionais
- Gestão de visitas

#### 👩‍💼 Assistente Social
- Visualização de informações das crianças
- Cadastro de responsáveis
- Registro de visitas
- Relatórios básicos

## 🔑 Primeiros Passos

### 1. Fazendo Login

1. Acesse o sistema através do navegador
2. Digite seu **usuário** e **senha**
3. Clique em **"Entrar"**

**Usuário padrão do sistema:**
- Usuário: `admin`
- Senha: `Admin@123`

### 2. Navegação Principal

Após o login, você verá o **Dashboard** com:
- **Estatísticas gerais** (número de crianças, movimentos do mês)
- **Alertas importantes** (permanência longa, maioridade)
- **Gráficos demográficos** (distribuição por sexo e idade)

### 3. Menu Principal

O menu lateral contém as seguintes seções:
- 🏠 **Dashboard**: Visão geral do sistema
- 👶 **Crianças**: Gestão do cadastro de crianças
- 🔄 **Movimentos**: Entradas e saídas
- 👥 **Responsáveis**: Gestão de responsáveis e visitantes
- 📊 **Relatórios**: Relatórios e estatísticas
- ⚠️ **Alertas**: Alertas e notificações
- ⚙️ **Configurações**: Configurações do sistema (apenas Admin)

## 👶 Gestão de Crianças

### Cadastrando uma Nova Criança

1. Acesse **"Crianças"** no menu lateral
2. Clique no botão **"+ Nova Criança"**
3. Preencha as informações obrigatórias:
   - **Nome Completo** (obrigatório)
   - **Status** (obrigatório)

4. Preencha as informações adicionais:
   - **Nome Social** (se aplicável)
   - **Data de Nascimento**
   - **Sexo**
   - **Documentos** (CPF, RG, Certidão de Nascimento, NIS)
   - **Cor/Raça**
   - **Escolaridade**
   - **Histórico Médico**
   - **Histórico Educacional**
   - **Observações**

5. **Upload de Foto** (opcional):
   - Clique em "Escolher arquivo"
   - Selecione uma imagem (JPG, PNG)
   - Tamanho máximo: 5MB

6. Clique em **"Salvar"**

### Status das Crianças

- **Ativa**: Criança atualmente na instituição
- **Aguardando Adoção**: Em processo de habilitação para adoção
- **Em Processo de Adoção**: Adoção em andamento
- **Reintegrada**: Retornou à família de origem
- **Transferida**: Transferida para outra instituição

### Visualizando Informações

1. Na lista de crianças, clique no ícone **👁️ (olho)** para visualizar
2. Será exibida uma janela com todas as informações da criança
3. Para editar, clique em **"Editar"** (se tiver permissão)

### Editando Informações

1. Na lista de crianças, clique no ícone **✏️ (lápis)**
2. Modifique as informações necessárias
3. Clique em **"Atualizar"**

### Filtros e Busca

Use os filtros disponíveis para encontrar crianças:
- **Busca por nome**: Digite o nome na caixa de pesquisa
- **Status**: Filtre por status específico
- **Sexo**: Filtre por sexo
- **Idade**: Defina faixa etária (idade mínima e máxima)

## 🔄 Movimentos de Entrada e Saída

### Registrando uma Entrada

1. Acesse **"Movimentos"** no menu lateral
2. Clique em **"+ Novo Movimento"**
3. Selecione **"Entrada"** como tipo
4. Preencha as informações:
   - **Criança** (selecione da lista ou cadastre nova)
   - **Data do Movimento**
   - **Motivo da Entrada**
   - **Origem** (Conselho Tutelar, Hospital, etc.)
   - **Condições de Chegada**
   - **Observações**

5. **Anexar Documentos** (opcional):
   - Clique em "Escolher arquivo"
   - Selecione documentos relevantes (PDF, DOC, etc.)

6. Clique em **"Salvar"**

### Registrando uma Saída

1. Siga os mesmos passos da entrada
2. Selecione **"Saída"** como tipo
3. Preencha:
   - **Criança** (deve estar com status "Ativa")
   - **Data do Movimento**
   - **Motivo da Saída**
   - **Destino** (Família, Adoção, Transferência)
   - **Condições de Saída**
   - **Observações**

4. Anexe documentos de saída se necessário
5. Clique em **"Salvar"**

### Confirmando Movimentos

Movimentos criados ficam **pendentes** até confirmação:

1. Na lista de movimentos, identifique os pendentes (badge amarelo)
2. Clique no ícone **✅ (confirmar)**
3. Revise as informações
4. Clique em **"Confirmar Movimento"**

**Nota**: Apenas Gestores e Administradores podem confirmar movimentos.

## 👥 Gestão de Responsáveis e Visitantes

### Cadastrando um Responsável

1. Acesse **"Responsáveis"** no menu lateral
2. Clique em **"+ Novo Responsável"**
3. Preencha as informações:
   - **Nome Completo** (obrigatório)
   - **Tipo** (Familiar, Profissional, Voluntário, Outro)
   - **CPF**
   - **RG**
   - **Telefones**
   - **Email**
   - **Endereço completo**
   - **Relação com a criança**
   - **Observações**

4. Clique em **"Salvar"**

### Tipos de Responsáveis

- **Familiar**: Parentes das crianças
- **Profissional**: Advogados, psicólogos, assistentes sociais
- **Voluntário**: Pessoas que prestam serviços voluntários
- **Outro**: Outros tipos de responsáveis

### Aprovando Responsáveis

Responsáveis cadastrados ficam **pendentes** até aprovação:

1. Na lista, identifique os pendentes (badge laranja)
2. Clique no ícone **✅ (aprovar)**
3. Revise as informações
4. Clique em **"Aprovar Responsável"**

### Registrando Visitas

1. Na lista de responsáveis, clique em **"Registrar Visita"**
2. Preencha:
   - **Criança visitada**
   - **Data e hora da visita**
   - **Duração**
   - **Motivo da visita**
   - **Observações**

3. Clique em **"Registrar"**

### Autorizações de Visita

- Responsáveis **aprovados** podem visitar as crianças
- Responsáveis **pendentes** precisam de autorização especial
- Mantenha sempre atualizada a lista de pessoas autorizadas

## 📊 Relatórios e Alertas

### Relatórios Disponíveis

#### 1. Relatório por Período
- Mostra entradas e saídas em um período específico
- Selecione data inicial e final
- Clique em **"Gerar Relatório"**

#### 2. Relatório Demográfico
- Distribuição por sexo, idade e cor/raça
- Gráficos automáticos
- Exportação em PDF

#### 3. Relatório de Visitas
- Lista todas as visitas em um período
- Frequência de visitas por criança
- Duração média das visitas

#### 4. Relatório de Auditoria
- Log de todas as ações no sistema
- Filtros por usuário, data e tipo de ação
- **Disponível apenas para Administradores**

### Sistema de Alertas

O sistema gera alertas automáticos para:

#### ⚠️ Permanência Longa
- Crianças com mais de 2 anos na instituição
- Revisão necessária do caso

#### 📅 Proximidade da Maioridade
- Crianças próximas de completar 18 anos
- Planejamento de transição necessário

#### 📋 Movimentos Pendentes
- Movimentos aguardando confirmação
- Responsáveis aguardando aprovação

### Exportando Relatórios

1. Gere o relatório desejado
2. Clique em **"Exportar PDF"**
3. O arquivo será baixado automaticamente

## ⚙️ Configurações e Administração

### Gerenciamento de Usuários (Apenas Administradores)

#### Criando Novo Usuário
1. Acesse **"Configurações"** → **"Usuários"**
2. Clique em **"+ Novo Usuário"**
3. Preencha:
   - **Nome Completo**
   - **Nome de Usuário**
   - **Email**
   - **CPF**
   - **Nível de Acesso**
   - **Senha temporária**

4. Clique em **"Criar Usuário"**

#### Editando Usuários
1. Na lista de usuários, clique em **"Editar"**
2. Modifique as informações necessárias
3. Para alterar senha, marque **"Alterar Senha"**
4. Clique em **"Atualizar"**

#### Desativando Usuários
1. Na lista de usuários, clique em **"Desativar"**
2. Confirme a ação
3. O usuário não poderá mais fazer login

### Configurações de Segurança

#### Alterando Sua Senha
1. Clique no seu nome no canto superior direito
2. Selecione **"Alterar Senha"**
3. Digite a senha atual
4. Digite a nova senha (duas vezes)
5. Clique em **"Alterar"**

#### Requisitos de Senha
- Mínimo 8 caracteres
- Pelo menos 1 letra maiúscula
- Pelo menos 1 letra minúscula
- Pelo menos 1 número
- Pelo menos 1 caractere especial

### Backup e Manutenção

#### Backup dos Dados
- O sistema faz backup automático diário
- Para backup manual, contate o administrador do sistema

#### Logs de Auditoria
- Todas as ações são registradas
- Logs são mantidos por 7 anos (conformidade LGPD)
- Acesso restrito a Administradores

## ❓ Perguntas Frequentes

### 1. Esqueci minha senha, o que fazer?
Entre em contato com o administrador do sistema para redefinir sua senha.

### 2. Posso cadastrar uma criança sem todos os documentos?
Sim, apenas o nome completo e status são obrigatórios. Os demais dados podem ser preenchidos posteriormente.

### 3. Como faço para transferir uma criança para outra instituição?
1. Registre um movimento de saída
2. Selecione "Transferência" como motivo
3. Informe a instituição de destino
4. Anexe os documentos necessários

### 4. Posso editar informações de uma criança que já saiu?
Sim, mas apenas para correções. Movimentos confirmados não podem ser alterados.

### 5. Como visualizar o histórico completo de uma criança?
Na página de detalhes da criança, clique na aba "Histórico" para ver todos os movimentos e visitas.

### 6. O que fazer se o sistema estiver lento?
1. Verifique sua conexão com a internet
2. Feche outras abas do navegador
3. Se persistir, contate o suporte técnico

### 7. Posso acessar o sistema pelo celular?
Sim, o sistema é responsivo e funciona em dispositivos móveis.

### 8. Como gerar um relatório personalizado?
Use os filtros disponíveis nos relatórios padrão. Para relatórios específicos, contate o administrador.

### 9. O sistema está em conformidade com a LGPD?
Sim, o sistema foi desenvolvido seguindo todas as diretrizes da LGPD, incluindo criptografia de dados sensíveis e logs de auditoria.

### 10. Como reportar um problema ou sugerir melhorias?
Entre em contato através do email: suporte@orfanato.com

## 📞 Suporte Técnico

**Email**: suporte@orfanato.com  
**Telefone**: (11) 1234-5678  
**Horário**: Segunda a Sexta, 8h às 18h

### Informações Importantes para o Suporte
Ao entrar em contato, tenha em mãos:
- Seu nome de usuário
- Descrição detalhada do problema
- Mensagem de erro (se houver)
- Navegador utilizado
- Horário em que o problema ocorreu

---

**Este manual é atualizado regularmente. Versão atual: 1.0 - Janeiro 2024**

