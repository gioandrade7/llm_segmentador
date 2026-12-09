%%
Gabarito de segmentação — edital-sorteio (Edital de Sorteio Público, Concorrência nº 017/2023 — SECOM/AM)
Texto-fonte: text_extraction/out/edital-sorteio/paginas
Status: escrito à mão a partir das páginas extraídas de text_extraction/data/pdf/EDITAL-DE-SORTEIO-PUBLICO.pdf
  com `pdf_extract.py --estrategia blocos` (o pymupdf4llm põe o título e o item 1 depois do item 2) e
  conferido nó a nó.

Sintaxe:
- Uma linha por nó: `- [tipo] início do trecho`; indentação de 2 espaços por nível
- Tipos: epígrafe (título e número da concorrência), número (N., N.N, N.N.N — aninhados pela quantidade de
  segmentos), fecho (local e data, assinatura e cargo)
- Os itens 1. a 9. não têm rubrica: são parágrafos numerados, não seções
- A lista a), b), c) no meio do item 2 é enumeração em linha: pertence ao item 2
- O 5.2 vem sem o ponto final do marcador («5.2 ÉRICO…») e é nó como os irmãos
- Os itens 4.1 e 8.3.3 vêm colados no fim da linha anterior na extração; são nós
%%

- Documento
  - [epígrafe] EDITAL DE SORTEIO PÚBLICO
  - [número] 1. A Secretaria de Estado de Comunicação Social
  - [número] 2. O procedimento licitatório tem como propósito
  - [número] 3. A sessão pública ocorrerá no dia 02 de janeiro
  - [número] 4. Profissionais do Poder Executivo do Estado do
    - [número] 4.1. PAULO JORGE BAHIA MARQUES JÚNIOR
    - [número] 4.2. JAQUELINE PIMENTA ALVES
    - [número] 4.3. LARISSA DANIELLE TINOCO PACHECO
    - [número] 4.4. MANUELLA DE BARROS SILVA PEDROSA
    - [número] 4.5. JOCILENE NASCIMENTO DAS CHAGAS
    - [número] 4.6. LORENNA DE SOUZA SERRÃO
  - [número] 5. Profissionais sem vínculo funcional ou contratual
    - [número] 5.1. SHALON MENDONÇA ISRAEL
    - [número] 5.2 ÉRICO PENA HOSANNAH
    - [número] 5.3. CÁSSIA JORDANA FIDELES DA SILVA
    - [número] 5.4. JORGEMAR MOREIRA MONTEIRO
    - [número] 5.5. MARCELLO SILVA DE PAULO
  - [número] 6. Todos os profissionais relacionados nos itens 4
  - [número] 7. Em até 48 (quarenta e oito) horas antes da
  - [número] 8. O sorteio dos profissionais será processado
    - [número] 8.1. No dia e local indicados no preâmbulo
    - [número] 8.2. Cada pedaço de papel será inserido em uma
    - [número] 8.3. Serão realizados quatro sorteios subsequentes
      - [número] 8.3.1. Um sorteio destinado à eleição de 02
      - [número] 8.3.2. Um sorteio destinado à eleição de 01
      - [número] 8.3.3. Um sorteio destinado à escolha dos suplentes
      - [número] 8.3.4. Outro sorteio destinado à escolha do
  - [número] 9. Ao final do sorteio, será lavrada ata da sessão
  - [fecho] SECRETARIA DE ESTADO DE COMUNICAÇÃO SOCIAL – SECOM, em
