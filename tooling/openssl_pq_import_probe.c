/* Probe raw-key import/export paths for OpenSSL 3.5 PQ algorithms.
 * Build: cc -O2 -o /tmp/openssl_pq_import_probe openssl_pq_import_probe.c -lcrypto
 */
#include <openssl/evp.h>
#include <openssl/core_names.h>
#include <openssl/params.h>
#include <openssl/err.h>
#include <stdio.h>
#include <string.h>

static void dump_err(const char* where)
{
   unsigned long e;
   fprintf(stderr, "ERROR at %s:\n", where);
   while ((e = ERR_get_error()) != 0)
      fprintf(stderr, "  %s\n", ERR_error_string(e, NULL));
}

int main(void)
{
   printf("OpenSSL %s\n", OpenSSL_version(OPENSSL_VERSION));

   /* ML-DSA-87: seeded keygen, export raw, re-import, sign, verify. */
   {
      unsigned char seed[32]; memset(seed, 0x33, sizeof seed);
      EVP_PKEY_CTX* ctx = EVP_PKEY_CTX_new_from_name(NULL, "ML-DSA-87", NULL);
      EVP_PKEY* pkey = NULL;
      OSSL_PARAM params[2];
      EVP_PKEY_keygen_init(ctx);
      params[0] = OSSL_PARAM_construct_octet_string(OSSL_PKEY_PARAM_ML_DSA_SEED, seed, sizeof seed);
      params[1] = OSSL_PARAM_construct_end();
      EVP_PKEY_CTX_set_params(ctx, params);
      if (EVP_PKEY_generate(ctx, &pkey) != 1) dump_err("mldsa gen");
      EVP_PKEY_CTX_free(ctx);
      unsigned char sk[5000], pk[2592]; size_t sklen = sizeof sk, pklen = sizeof pk;
      EVP_PKEY_get_raw_private_key(pkey, sk, &sklen);
      EVP_PKEY_get_raw_public_key(pkey, pk, &pklen);
      printf("ML-DSA sk=%zu pk=%zu\n", sklen, pklen);

      EVP_PKEY* imp = EVP_PKEY_new_raw_private_key(EVP_PKEY_ML_DSA_87, NULL, sk, sklen);
      printf("ML-DSA raw private import: %s\n", imp ? "OK" : "FAIL");
      if (!imp) dump_err("mldsa import");
      EVP_PKEY* imp_pub = EVP_PKEY_new_raw_public_key(EVP_PKEY_ML_DSA_87, NULL, pk, pklen);
      printf("ML-DSA raw public import: %s\n", imp_pub ? "OK" : "FAIL");
      if (!imp_pub) dump_err("mldsa pub import");
      if (imp && imp_pub) {
         const unsigned char m[] = "x"; unsigned char sig[5000]; size_t siglen = sizeof sig;
         EVP_MD_CTX* s = EVP_MD_CTX_new();
         EVP_DigestSignInit(s, NULL, NULL, NULL, imp);
         EVP_DigestSign(s, sig, &siglen, m, 1);
         EVP_MD_CTX_free(s);
         EVP_MD_CTX* v = EVP_MD_CTX_new();
         EVP_DigestVerifyInit(v, NULL, NULL, NULL, imp_pub);
         printf("ML-DSA imported sign/verify: %s\n",
                EVP_DigestVerify(v, sig, siglen, m, 1) == 1 ? "OK" : "FAIL");
         EVP_MD_CTX_free(v);
      }
      EVP_PKEY_free(imp); EVP_PKEY_free(imp_pub); EVP_PKEY_free(pkey);
   }

   /* ML-KEM-1024: seeded keygen, raw export/import, decaps. */
   {
      unsigned char seed[64]; memset(seed, 0x44, sizeof seed);
      EVP_PKEY_CTX* ctx = EVP_PKEY_CTX_new_from_name(NULL, "ML-KEM-1024", NULL);
      EVP_PKEY* pkey = NULL;
      OSSL_PARAM params[2];
      EVP_PKEY_keygen_init(ctx);
      params[0] = OSSL_PARAM_construct_octet_string(OSSL_PKEY_PARAM_ML_KEM_SEED, seed, sizeof seed);
      params[1] = OSSL_PARAM_construct_end();
      EVP_PKEY_CTX_set_params(ctx, params);
      if (EVP_PKEY_generate(ctx, &pkey) != 1) dump_err("mlkem gen");
      EVP_PKEY_CTX_free(ctx);
      unsigned char dk[4000], ek[2000]; size_t dklen = sizeof dk, eklen = sizeof ek;
      EVP_PKEY_get_raw_private_key(pkey, dk, &dklen);
      EVP_PKEY_get_raw_public_key(pkey, ek, &eklen);
      printf("ML-KEM dk=%zu ek=%zu\n", dklen, eklen);

      EVP_PKEY* pub = EVP_PKEY_new_raw_public_key_ex(NULL, "ML-KEM-1024", NULL, ek, eklen);
      EVP_PKEY* priv = EVP_PKEY_new_raw_private_key_ex(NULL, "ML-KEM-1024", NULL, dk, dklen);
      printf("ML-KEM raw public import: %s, raw private import: %s\n",
             pub ? "OK" : "FAIL", priv ? "OK" : "FAIL");
      if (!pub) dump_err("mlkem pub import");
      if (!priv) dump_err("mlkem priv import");
      if (pub && priv) {
         unsigned char ct[1568], ss1[32], ss2[32]; size_t ctlen = sizeof ct, ss1len = 32, ss2len = 32;
         EVP_PKEY_CTX* e = EVP_PKEY_CTX_new_from_pkey(NULL, pub, NULL);
         EVP_PKEY_encapsulate_init(e, NULL);
         printf("ML-KEM encaps: %s\n", EVP_PKEY_encapsulate(e, ct, &ctlen, ss1, &ss1len) == 1 ? "OK" : "FAIL");
         EVP_PKEY_CTX_free(e);
         EVP_PKEY_CTX* d = EVP_PKEY_CTX_new_from_pkey(NULL, priv, NULL);
         EVP_PKEY_decapsulate_init(d, NULL);
         printf("ML-KEM decaps: %s\n", EVP_PKEY_decapsulate(d, ss2, &ss2len, ct, ctlen) == 1 ? "OK" : "FAIL");
         printf("ML-KEM ss match: %s\n", memcmp(ss1, ss2, 32) == 0 ? "YES" : "NO");
         EVP_PKEY_CTX_free(d);
      }
      EVP_PKEY_free(pub); EVP_PKEY_free(priv); EVP_PKEY_free(pkey);
   }

   /* SLH-DSA-SHA2-128s: raw export/import and signing. */
   {
      EVP_PKEY_CTX* ctx = EVP_PKEY_CTX_new_from_name(NULL, "SLH-DSA-SHA2-128s", NULL);
      EVP_PKEY* pkey = NULL;
      EVP_PKEY_keygen_init(ctx);
      if (EVP_PKEY_generate(ctx, &pkey) != 1) dump_err("slh gen");
      EVP_PKEY_CTX_free(ctx);
      unsigned char sk[200], pk[100]; size_t sklen = sizeof sk, pklen = sizeof pk;
      EVP_PKEY_get_raw_private_key(pkey, sk, &sklen);
      EVP_PKEY_get_raw_public_key(pkey, pk, &pklen);
      printf("SLH-DSA-128s sk=%zu pk=%zu\n", sklen, pklen);

      EVP_PKEY* imp = EVP_PKEY_new_raw_private_key(EVP_PKEY_SLH_DSA_SHA2_128S, NULL, sk, sklen);
      EVP_PKEY* imp_pub = EVP_PKEY_new_raw_public_key(EVP_PKEY_SLH_DSA_SHA2_128S, NULL, pk, pklen);
      printf("SLH-DSA raw private import: %s, raw public import: %s\n",
             imp ? "OK" : "FAIL", imp_pub ? "OK" : "FAIL");
      if (!imp) dump_err("slh priv import");
      if (!imp_pub) dump_err("slh pub import");
      if (imp && imp_pub) {
         const unsigned char m[] = "x"; unsigned char sig[8000]; size_t siglen = sizeof sig;
         EVP_MD_CTX* s = EVP_MD_CTX_new();
         EVP_DigestSignInit(s, NULL, NULL, NULL, imp);
         printf("SLH-DSA sign: %s len=%zu\n", EVP_DigestSign(s, sig, &siglen, m, 1) == 1 ? "OK" : "FAIL", siglen);
         EVP_MD_CTX_free(s);
         EVP_MD_CTX* v = EVP_MD_CTX_new();
         EVP_DigestVerifyInit(v, NULL, NULL, NULL, imp_pub);
         printf("SLH-DSA verify: %s\n", EVP_DigestVerify(v, sig, siglen, m, 1) == 1 ? "OK" : "FAIL");
         EVP_MD_CTX_free(v);
      }
      EVP_PKEY_free(imp); EVP_PKEY_free(imp_pub); EVP_PKEY_free(pkey);
   }

   /* SLH-DSA seeded keygen: probe seed sizes 48 and 96. */
   {
      const size_t sizes[] = {48, 96};
      for (int i = 0; i < 2; ++i) {
         unsigned char seed[96]; memset(seed, 0x55, sizeof seed);
         EVP_PKEY_CTX* ctx = EVP_PKEY_CTX_new_from_name(NULL, "SLH-DSA-SHA2-128s", NULL);
         EVP_PKEY* pkey = NULL;
         OSSL_PARAM params[2];
         EVP_PKEY_keygen_init(ctx);
         params[0] = OSSL_PARAM_construct_octet_string(OSSL_PKEY_PARAM_SLH_DSA_SEED, seed, sizes[i]);
         params[1] = OSSL_PARAM_construct_end();
         EVP_PKEY_CTX_set_params(ctx, params);
         int ok = EVP_PKEY_generate(ctx, &pkey);
         printf("SLH-DSA seeded keygen with %zu-byte seed: %s\n", sizes[i], ok == 1 ? "OK" : "FAIL");
         if (!ok) dump_err("slh seed");
         EVP_PKEY_free(pkey);
         EVP_PKEY_CTX_free(ctx);
         ERR_clear_error();
      }
   }
   return 0;
}
