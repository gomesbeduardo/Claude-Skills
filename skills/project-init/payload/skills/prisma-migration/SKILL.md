---
name: prisma-migration
description: Cria e valida migration do Prisma neste projeto. Use ao mudar schema.prisma, adicionar tabela/coluna/índice, ou quando o client gerado ficou dessincronizado.
---

# prisma-migration

## When to use

- Mudou `prisma/schema.prisma` e precisa da migration correspondente.
- Adicionou tabela, coluna, enum, índice ou relação.
- O client gerado está dessincronizado (typecheck reclama de campo que existe no schema).
- Precisa provar que a migration aplica limpa num banco vazio antes de abrir PR.

## What it does

Gera a migration, regenera o client no path configurado, e valida que a migration aplica de zero. As convenções de banco deste projeto moram em `docs/agents/architecture.md` § Banco de dados — essa doc é a fonte de verdade.

## Travas que esta skill respeita

- **Nunca editar migration existente** — sempre migration nova. Migration já aplicada em qualquer ambiente é imutável; editar dessincroniza o histórico de quem já aplicou.
- **Nunca rodar `prisma migrate reset` sem confirmação explícita do humano** — apaga os dados. Não existe "reset rápido só pra testar".
- **Identificador interno sequencial nunca vai pra superfície** — id opaco na API/URL, sequencial só interno.

## Workflow

1. Editar `prisma/schema.prisma`. Para toda foreign key nova, adicionar o índice:

   ```prisma
   @@index([campoFk])
   ```

   Postgres não cria índice de FK automaticamente — sem isso, o JOIN faz full scan.

2. Gerar a migration (nome descritivo, kebab-case, diz o **que** muda):

   ```bash
   pnpm prisma migrate dev --name <o-que-muda>
   ```

3. **Ler o SQL gerado** antes de seguir — `prisma/migrations/<timestamp>_<nome>/migration.sql`. O que procurar:
   - `DROP COLUMN` / `DROP TABLE` → perda de dado. Confirmar com o humano.
   - `NOT NULL` em coluna nova numa tabela com dados → precisa de default ou de migration em duas etapas (adicionar nullable → backfill → tornar NOT NULL).
   - Rename detectado como drop+create → perde os dados; reescrever à mão como `ALTER TABLE ... RENAME`.

4. Regenerar o client:

   ```bash
   {{TODO:comando-de-generate}}
   ```

   > Preencher no init (Ato 5): o comando de generate deste projeto e o path do client gerado.
   > Se o client sai no path default, `pnpm prisma generate` basta.

5. Validar que aplica limpa de zero — é o passo que pega migration que só funciona no *seu* banco:

   ```bash
   pnpm prisma migrate diff --from-empty --to-schema-datamodel prisma/schema.prisma --script > /dev/null && echo "schema coerente"
   pnpm prisma migrate status
   ```

6. `pnpm typecheck` e rodar os testes que tocam o modelo mudado.

7. Commitar schema + migration + qualquer mudança de tipo **no mesmo commit**. Schema sem a migration correspondente é um estado que não existe.

## Anti-patterns

- **Editar `migration.sql` já commitado/aplicado.** Sempre migration nova, mesmo pra corrigir a anterior.
- **`prisma db push` em projeto com migrations.** Ele muda o banco sem registrar histórico e dessincroniza todo mundo.
- **Migration com nome genérico** (`update`, `fix`, `changes`) — o histórico fica ilegível.
- **Adicionar FK sem `@@index`.** Custa nada agora, custa caro depois.
- **Confiar no `migrate dev` pra rename.** Ele adivinha drop+create e você perde dado.
- **Commitar schema sem a migration** (ou vice-versa).

## When stuck

- `migrate dev` quer resetar o banco → há drift entre banco e histórico. **Não aceitar o reset.** Rodar `pnpm prisma migrate status` pra ver o que divergiu e resolver com migration nova.
- Typecheck reclama de campo que está no schema → o client não foi regenerado (passo 4). Em worktree, o client é por-worktree.
- Migration aplica local e falha no CI → quase sempre `NOT NULL` sem default sobre dado existente, ou dependência de ordem entre migrations.
- Precisa mudar tipo de coluna com dados → duas migrations: adicionar coluna nova, backfill, e só depois remover a antiga. Nunca num passo só.
