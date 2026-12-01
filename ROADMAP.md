# Roteiro

Estado em dezembro de 2026. Só entra aqui o que existe ou o que está decidido; sem datas inventadas.

## Pronto

- [x] Servidor MCP (stdio) com 11 ferramentas sobre o regime geral da API oficial
- [x] Cálculo conferido contra o exemplo da documentação oficial (CBS 42,24 e IBS 0,48 no exemplo de 3 itens)
- [x] Testes com API falsa e teste opcional contra a API real
- [x] Dockerfile do servidor MCP

## Próximo

- [ ] Simples Nacional ([calculadora-rtc-simples-nacional](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional))
- [ ] DANFSe ([calculadora-rtc-gerador-danfse](https://github.com/ReceitaFederal/calculadora-rtc-gerador-danfse))
- [ ] Publicar no PyPI (`pip install reforma-tributaria-mcp`)
- [ ] docker-compose subindo a API oficial junto com o MCP
- [ ] Integração contínua rodando os testes a cada pull request

## Fora do escopo

Emissão de nota fiscal, certificado digital e qualquer coisa que guarde dados do usuário. Este projeto só consulta e calcula.
