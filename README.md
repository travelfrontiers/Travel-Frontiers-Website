# Travel Frontiers — site público

Este repositório contém apenas os ficheiros públicos do site e a geração estática do fórum. O CRM, a API, as automações privadas, as bases de dados e o histórico anterior são mantidos separadamente.

## Construir e validar o site

```sh
python -m pip install -r scripts/forum-pages-requirements.txt
python scripts/build-forum-pages.py --out _pages
python scripts/verify-forum-pages.py _pages
python -m http.server 8000 --directory _pages
```

Aceder a http://localhost:8000/ para a validação local à raiz do domínio. O build recompõe as páginas dedicadas e o índice a partir de `forum/posts`, preservando os identificadores públicos dos guias. A área de administração apenas redireciona para a aplicação existente em `promo.travelfrontiers.pt`.

O repositório pode usar o GitHub Actions para verificar e publicar o bundle. O domínio de produção só deve ser associado após a aprovação da migração; o ficheiro `CNAME` está intencionalmente ausente na preparação do novo repositório. O URL de projeto padrão do GitHub Pages inclui um subdiretório, logo uma validação à raiz do domínio não se deve confundir com uma validação desse URL. Não alterar a configuração de Pages do repositório original até à transição aprovada. O projeto continua a usar `https://www.travelfrontiers.pt` como URL canónico de produção.
