# @intelligent-machine/storage

Camada de armazenamento de imagens em **Cloudflare R2**. Inspirada no serviço de
storage do `cardonium-api`, porém com **configuração de buckets própria** — só os
acessos ao R2 (account id + chaves) são reaproveitados, nunca os buckets.

## Uso

```js
import { createStorage } from '@intelligent-machine/storage';

const storage = createStorage(); // lê R2_* do process.env

await storage.upload({
  bucket: storage.buckets.originals,
  key: 'M-01.png',
  body: base64String,        // Buffer ou string base64
  contentType: 'image/png',
});

const url = await storage.getSignedURL({
  bucket: storage.buckets.processed,
  key: 'M-01.png',
  expiresIn: 3600,
});
```

## Variáveis de ambiente

| Variável                | Descrição                          |
| ----------------------- | ---------------------------------- |
| `R2_ACCOUNT_ID`         | Account id do Cloudflare R2        |
| `R2_ACCESS_KEY_ID`      | Access key                         |
| `R2_SECRET_ACCESS_KEY`  | Secret key                         |
| `R2_ORIGINALS_BUCKET`   | Bucket das imagens originais       |
| `R2_PROCESSED_BUCKET`   | Bucket das imagens processadas     |

## Testes

```bash
npm test
```
