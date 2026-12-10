/* Probe OpenSSL 3.5 native PQ support used by fc PQ backends.
 * Build: cc -O2 -o /tmp/openssl_pq_probe openssl_pq_probe.c -lcrypto
 * Not part of the build; diagnostic only.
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

static EVP_PKEY* gen_seeded(const char* alg, const unsigned char* seed, size_t seedlen)
{
   EVP_PKEY_CTX* ctx = EVP_PKEY_CTX_new_from_name(NULL, alg, NULL);
   EVP_PKEY* pkey = NULL;
   OSSL_PARAM params[2];
   if (!ctx) { dump_err("ctx_new"); return NULL; }
   if (EVP_PKEY_keygen_init(ctx) != 1) { dump_err("keygen_init"); EVP_PKEY_CTX_free(ctx); return NULL; }
   params[0] = OSSL_PARAM_construct_octet_string(
      strstr(alg, "ML-KEM") ? OSSL_PKEY_PARAM_ML_KEM_SEED : OSSL_PKEY_PARAM_ML_DSA_SEED,
      (void*)seed, seedlen);
   params[1] = OSSL_PARAM_construct_end();
   if (EVP_PKEY_CTX_set_params(ctx, params) != 1) { dump_err("set_params"); }
   if (EVP_PKEY_generate(ctx, &pkey) != 1) { dump_err("generate"); EVP_PKEY_CTX_free(ctx); return NULL; }
   EVP_PKEY_CTX_free(ctx);
   return pkey;
}

static void show_raw_sizes(EVP_PKEY* pkey, const char* label)
{
   size_t sklen = 0, pklen = 0;
   if (EVP_PKEY_get_raw_private_key(pkey, NULL, &sklen) == 1)
      printf("%s raw private len=%zu\n", label, sklen);
   else { printf("%s raw private export unsupported\n", label); ERR_clear_error(); }
   if (EVP_PKEY_get_raw_public_key(pkey, NULL, &pklen) == 1)
      printf("%s raw public len=%zu\n", label, pklen);
   else { printf("%s raw public export unsupported\n", label); ERR_clear_error(); }
}

static void test_mldsa(void)
{
   unsigned char seed[32];
   memset(seed, 0x11, sizeof seed);
   EVP_PKEY* a = gen_seeded("ML-DSA-87", seed, sizeof seed);
   EVP_PKEY* b = gen_seeded("ML-DSA-87", seed, sizeof seed);
   if (!a || !b) return;
   show_raw_sizes(a, "ML-DSA-87");

   unsigned char pka[2592], pkb[2592];
   size_t pka_len = sizeof pka, pkb_len = sizeof pkb;
   if (EVP_PKEY_get_raw_public_key(a, pka, &pka_len) != 1 ||
       EVP_PKEY_get_raw_public_key(b, pkb, &pkb_len) != 1) { dump_err("mldsa pub"); }
   else printf("ML-DSA-87 seeded keygen deterministic: %s\n",
               (pka_len == pkb_len && memcmp(pka, pkb, pka_len) == 0) ? "YES" : "NO");

   const unsigned char msg[] = "probe";
   unsigned char sig[5000];
   size_t siglen = sizeof sig;
   EVP_MD_CTX* sctx = EVP_MD_CTX_new();
   if (EVP_DigestSignInit(sctx, NULL, NULL, NULL, a) != 1) dump_err("mldsa sign init");
   else if (EVP_DigestSign(sctx, sig, &siglen, msg, sizeof msg - 1) != 1) dump_err("mldsa sign");
   else printf("ML-DSA-87 signature len=%zu\n", siglen);
   EVP_MD_CTX_free(sctx);

   EVP_MD_CTX* vctx = EVP_MD_CTX_new();
   if (EVP_DigestVerifyInit(vctx, NULL, NULL, NULL, a) != 1) dump_err("mldsa verify init");
   else printf("ML-DSA-87 verify: %s\n",
               EVP_DigestVerify(vctx, sig, siglen, msg, sizeof msg - 1) == 1 ? "OK" : "FAIL");
   EVP_MD_CTX_free(vctx);
   EVP_PKEY_free(a); EVP_PKEY_free(b);
}

static void test_mlkem(void)
{
   unsigned char seed[64];
   memset(seed, 0x22, sizeof seed);
   EVP_PKEY* kp = gen_seeded("ML-KEM-1024", seed, sizeof seed);
   if (!kp) return;
   show_raw_sizes(kp, "ML-KEM-1024");

   unsigned char ct[1568], ss1[32], ss2[32];
   size_t ctlen = sizeof ct, ss1len = sizeof ss1, ss2len = sizeof ss2;
   EVP_PKEY_CTX* ectx = EVP_PKEY_CTX_new_from_pkey(NULL, kp, NULL);
   if (EVP_PKEY_encapsulate_init(ectx, NULL) != 1) dump_err("encaps init");
   else if (EVP_PKEY_encapsulate(ectx, ct, &ctlen, ss1, &ss1len) != 1) dump_err("encaps");
   else printf("ML-KEM-1024 ct len=%zu ss len=%zu\n", ctlen, ss1len);
   EVP_PKEY_CTX_free(ectx);

   EVP_PKEY_CTX* dctx = EVP_PKEY_CTX_new_from_pkey(NULL, kp, NULL);
   if (EVP_PKEY_decapsulate_init(dctx, NULL) != 1) dump_err("decaps init");
   else if (EVP_PKEY_decapsulate(dctx, ss2, &ss2len, ct, ctlen) != 1) dump_err("decaps");
   else printf("ML-KEM-1024 decaps: %s\n",
               (ss2len == ss1len && memcmp(ss1, ss2, ss1len) == 0) ? "MATCH" : "MISMATCH");
   EVP_PKEY_CTX_free(dctx);
   EVP_PKEY_free(kp);
}

static void test_slhdsa(void)
{
   EVP_PKEY_CTX* ctx = EVP_PKEY_CTX_new_from_name(NULL, "SLH-DSA-SHA2-128s", NULL);
   EVP_PKEY* pkey = NULL;
   if (!ctx) { dump_err("slh ctx"); return; }
   if (EVP_PKEY_keygen_init(ctx) != 1) dump_err("slh keygen init");
   else if (EVP_PKEY_generate(ctx, &pkey) != 1) dump_err("slh generate");
   EVP_PKEY_CTX_free(ctx);
   if (!pkey) return;
   show_raw_sizes(pkey, "SLH-DSA-SHA2-128s");

   const unsigned char msg[] = "probe";
   unsigned char sig[10000];
   size_t siglen = sizeof sig;
   EVP_MD_CTX* sctx = EVP_MD_CTX_new();
   if (EVP_DigestSignInit(sctx, NULL, NULL, NULL, pkey) != 1) dump_err("slh sign init");
   else if (EVP_DigestSign(sctx, sig, &siglen, msg, sizeof msg - 1) != 1) dump_err("slh sign");
   else printf("SLH-DSA signature len=%zu\n", siglen);
   EVP_MD_CTX_free(sctx);
   EVP_MD_CTX* vctx = EVP_MD_CTX_new();
   if (EVP_DigestVerifyInit(vctx, NULL, NULL, NULL, pkey) != 1) dump_err("slh verify init");
   else printf("SLH-DSA verify: %s\n",
               EVP_DigestVerify(vctx, sig, siglen, msg, sizeof msg - 1) == 1 ? "OK" : "FAIL");
   EVP_MD_CTX_free(vctx);
   EVP_PKEY_free(pkey);
}

int main(void)
{
   printf("OpenSSL %s\n", OpenSSL_version(OPENSSL_VERSION));
   test_mldsa();
   test_mlkem();
   test_slhdsa();
   return 0;
}
