<div align="center">
  <img src="images/empresa-logo.png" alt="Logo Infinity Code" width="180" />

  <h1>🔥 Sistema FornoFlow</h1>
  <p>
    <strong>Gestão inteligente de fluxo operacional, infraestrutura de rede e interface web integrada.</strong>
  </p>
  <p>
    Desenvolvido pela equipe <strong>Infinity Code</strong> • <em>Projeto Integrado — Turma DS1T</em>
  </p>

  ![Status](https://img.shields.io/badge/Status-Conclu%C3%ADdo-brightgreen?style=for-the-badge)
  ![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
  ![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
  ![Docker](https://img.shields.io/badge/Docker-Containers-2496ED?style=for-the-badge&logo=docker&logoColor=white)
  ![Nginx](https://img.shields.io/badge/Nginx-Web_Server-009639?style=for-the-badge&logo=nginx&logoColor=white)
  ![Debian](https://img.shields.io/badge/Linux-Debian-A81D33?style=for-the-badge&logo=debian&logoColor=white)
</div>

---

## 📋 Sobre o Projeto

O **FornoFlow** é uma solução completa desenvolvida como **Projeto Integrado da turma DS1T**, concebida pela **Infinity Code** para unir engenharia de software, experiência do usuário e infraestrutura de redes em um único ecossistema funcional.

Mais do que um código isolado, o projeto simula um ambiente corporativo real de ponta a ponta: desde o levantamento documental e prototipação de telas até a hospedagem em servidores Linux containerizados com resolução de domínio local (`.local`), portal institucional e aplicação interativa para operação diária.

* **Para Usuários:** Interface direta e intuitiva para acompanhar e gerenciar o fluxo operacional sem complexidade técnica.
* **Para Professores e Avaliadores:** Aplicação prática e interdisciplinar conectando todas as unidades curriculares do semestre em uma entrega coesa.
* **Para Recrutadores e Curiosos:** Arquitetura modular documentada, divisão clara de papéis de engenharia e implantação reproduzível em rede local ou desktop.

---

## 🎬 Demonstração do Sistema (Entrega Oficial)

Assista à apresentação completa do **FornoFlow** em operação, demonstrando a arquitetura cliente-servidor em rede local, o acesso via DNS (`.local`), a Landing Page e as funcionalidades do sistema principal:

<div align="center">
  <a href="https://youtu.be/J3alND3tLbM" target="_blank">
    <img src="./images/empresa-logo.png" alt="Demonstração do Sistema FornoFlow" width="600" />
  </a>
  <br /><br />
  <a href="https://youtu.be/J3alND3tLbM" target="_blank">
    <img src="https://img.shields.io/badge/Assistir_Demonstra%C3%A7%C3%A3o_no_YouTube-FF0000?style=for-the-badge&logo=youtube&logoColor=white" alt="Assistir no YouTube" />
  </a>
</div>

---

## 🎓 Integração Curricular (Matérias Aplicadas)

Cada componente do **FornoFlow** foi construído aplicando diretamente os fundamentos das cinco disciplinas do curso:

| Sigla | Unidade Curricular | Aplicação Prática no FornoFlow |
| :--- | :--- | :--- |
| **LER** | **Levantamento de Requisitos** | Documentação de Requisitos Funcionais (`RF`), Regras de Negócio (`RN`), escopo do sistema e criação dos Wireframes da Landing Page e da aplicação. |
| **LIMA** | **Linguagem de Marcação** | Estruturação semântica e estilização responsiva da **Landing Page** institucional servida via Nginx. |
| **LOPAL** | **Lógica de Programação** | Desenvolvimento das regras de negócio, fluxos de dados, validações e interatividade do sistema principal em **Python / Streamlit**. |
| **SOP** | **Sistemas Operacionais** | Configuração e administração de máquinas virtuais **Linux Debian** (servidor e cliente), gerenciamento de processos, serviços e empacotamento desktop (`.exe`). |
| **ARI** | **Arquitetura de Redes em IoT** | Topologia cliente-servidor, endereçamento IP estático, roteamento em modo Bridge, servidor **CoreDNS** (`.local`) e orquestração de serviços em **Docker**. |

---

## 🏗️ Arquitetura e Tecnologias

O ambiente de produção do **FornoFlow** opera sobre uma arquitetura de microsserviços isolados em contêineres Docker dentro de um servidor Linux Debian:

```text
[ Máquina Cliente (Windows / Linux) ]
                 │
                 ├──► Consulta DNS (Porta 53) ───► [ Container: CoreDNS (.local) ]
                 │
                 ├──► Acesso Web (Porta 80)  ────► [ Container: Nginx (Landing Page) ]
                 │
                 └──► Sistema (Porta 8501)   ────► [ Container: Python / Streamlit (FornoFlow) ]
```

### Stack Tecnológica
* **Back-end & Lógica:** Python 3, Streamlit, Banco de Dados / Persistência de Dados
* **Front-end & Marcação:** HTML5, CSS3, UI/UX Wireframing
* **Infraestrutura & DevOps:** Docker, Nginx Alpine, CoreDNS, Linux Debian, VirtualBox
* **Documentação & Gestão:** Especificação de Requisitos (`DOCX`), Prototipação e Versionamento com Git

---

## 📁 Estrutura do Repositório

```text
├── Documentos/
│   └── Levantamento de Requisitos/
│       ├── Sistema/          # Requisitos Funcionais (RF) e Regras de Negócio (RN)
│       └── Wireframes/       # Protótipos visuais das interfaces
├── landing-page/             # Código-fonte da página institucional (HTML/CSS/Assets)
├── docker/                   # Dockerfile, dependências e configuração dos contêineres
├── images/                   # Identidade visual e logo da Infinity Code
└── README.md                 # Documentação principal do projeto
```

---

## 🚀 Como Executar o Projeto

### Opção 1: Via Docker (Ambiente Servidor)
Com o Docker instalado no servidor Linux, construa e inicie os serviços da aplicação:

```bash
git clone [https://github.com/andremsoares/](https://github.com/andremsoares/)[nome-do-repositorio].git
cd [nome-do-repositorio]

docker build -t sistema-python ./docker
docker run -d --name fornoflow-python -p 8501:8501 sistema-python

docker run -d --name fornoflow-web -p 80:80 -v $(pwd)/landing-page:/usr/share/nginx/html:ro nginx:alpine
```

Após iniciar os contêineres, acesse pelo navegador:
* **Landing Page:** `http://localhost` (ou `http://192.168.0.10` na rede local)
* **Sistema FornoFlow:** `http://localhost:8501` (ou `http://192.168.0.10:8501`)

### Opção 2: Execução Local (Python)
Caso queira rodar apenas a interface do sistema diretamente na sua máquina:

```bash
pip install -r docker/requirements.txt
streamlit run app.py
```

---

## 👨‍💻 Equipe Infinity Code

Projeto idealizado, documentado e desenvolvido pelos integrantes abaixo, com divisão de responsabilidades técnicas:

| Integrante | Papel no Projeto | Principais Entregas Técnicas | Contato |
| :--- | :--- | :--- | :--- |
| **André Soares** | **Gerência do Projeto e Fullstack** | Coordenação do cronograma, integração entre front-end, back-end e infraestrutura de rede, documentação de requisitos e implantação. | [![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white)](https://github.com/andremsoares) [![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/andr%C3%A9-soares-6b2b4b323/) |
| **Renan Abreu** | **Desenvolvedor Front-end** | Prototipação de wireframes, identidade visual, desenvolvimento da Landing Page (HTML/CSS) e experiência de interface do usuário. | [![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white)](https://github.com/nansilvaabreu-ui) [![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/renan-abreu-67161834a/) |
| **Henrique Araujo** | **Desenvolvedor Back-end e DBA** | Arquitetura lógica em Python, modelagem e persistência de dados, regras de negócio e estruturação dos serviços da aplicação. | [![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white)](https://github.com/EhoRick) |

---

<div align="center">
  <sub>Desenvolvido com dedicação pela <strong>Infinity Code</strong> • Projeto Integrado DS1T (2026)</sub>
</div>