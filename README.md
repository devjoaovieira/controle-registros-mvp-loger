# Controle de Registros — MVP Loger

Aplicação web desenvolvida como Minimum Viable Product (MVP) na disciplina **Projeto de Software** (Cruzeiro do Sul Virtual), voltada à centralização e padronização de registros administrativos e operacionais.

## Arquitetura e Tecnologias
- **Arquitetura:** Monólito modular (Apresentação, Aplicação e Persistência)
- **Backend:** Python 3.12 + Flask 3.1.x
- **Frontend:** HTML5, CSS3 e JavaScript ES6+
- **Banco de Dados:** SQLite
- **Testes:** Pytest 8.x

## Requisitos do MVP
- **RF01:** Criar registro (status inicial `Pendente`)
- **RF02:** Consultar e filtrar registros (paginação de 20 itens)
- **RF03:** Editar registro (preservando identificador e data de criação)
- **RF04:** Autenticação e proteção de acesso (hash `scrypt`)
