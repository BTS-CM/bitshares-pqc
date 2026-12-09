/* Verify fc backend call sequences against NIST ACVP vectors using OpenSSL 3.5.
 * Modes:
 *   mldsa   <pk> <msg> <sig>
 *   slhdsa  <alg> <pk> <msg> <sig>
 *   kem     <dk> <ct> <ss>
 * Build: cc -O2 -o /tmp/openssl_pq_acvp_verify_probe openssl_pq_acvp_verify_probe.c -lcrypto
 */
#include <openssl/evp.h>
#include <openssl/err.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char* rd(const char* path, size_t* len)
{
   FILE* f = fopen(path, "rb");
   if (!f) { perror(path); exit(2); }
   fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
   unsigned char* b = malloc(n > 0 ? (size_t)n : 1);
   if (fread(b, 1, (size_t)n, f) != (size_t)n) { perror("fread"); exit(2); }
   fclose(f); *len = (size_t)n; return b;
}

static int verify(const char* alg, const char* pkp, const char* msgp, const char* sigp)
{
   size_t pklen, msglen, siglen;
   unsigned char* pk = rd(pkp, &pklen);
   unsigned char* msg = rd(msgp, &msglen);
   unsigned char* sig = rd(sigp, &siglen);
   EVP_PKEY* key = EVP_PKEY_new_raw_public_key_ex(NULL, alg, NULL, pk, pklen);
   if (!key) { ERR_print_errors_fp(stderr); return 2; }
   EVP_MD_CTX* ctx = EVP_MD_CTX_new();
   int ok = 0;
   if (EVP_DigestVerifyInit(ctx, NULL, NULL, NULL, key) == 1)
      ok = EVP_DigestVerify(ctx, sig, siglen, msg, msglen) == 1;
   else
      ERR_print_errors_fp(stderr);
   printf("%s verify: %s (pk %zu, msg %zu, sig %zu)\n", alg,
          ok ? "PASS" : "FAIL", pklen, msglen, siglen);
   EVP_MD_CTX_free(ctx); EVP_PKEY_free(key);
   free(pk); free(msg); free(sig);
   return ok ? 0 : 1;
}

static int kem_decap(const char* dkp, const char* ctp, const char* ssp)
{
   size_t dklen, ctlen, sslen;
   unsigned char* dk = rd(dkp, &dklen);
   unsigned char* ct = rd(ctp, &ctlen);
   unsigned char* ss = rd(ssp, &sslen);
   EVP_PKEY* key = EVP_PKEY_new_raw_private_key_ex(NULL, "ML-KEM-1024", NULL, dk, dklen);
   if (!key) { ERR_print_errors_fp(stderr); return 2; }
   EVP_PKEY_CTX* ctx = EVP_PKEY_CTX_new_from_pkey(NULL, key, NULL);
   unsigned char out[64]; size_t outlen = sizeof(out);
   int ok = 0;
   if (EVP_PKEY_decapsulate_init(ctx, NULL) == 1
       && EVP_PKEY_decapsulate(ctx, out, &outlen, ct, ctlen) == 1)
      ok = outlen == sslen && memcmp(out, ss, sslen) == 0;
   else
      ERR_print_errors_fp(stderr);
   printf("ML-KEM-1024 decaps: %s (dk %zu, ct %zu, ss %zu)\n",
          ok ? "PASS" : "FAIL", dklen, ctlen, outlen);
   EVP_PKEY_CTX_free(ctx); EVP_PKEY_free(key);
   free(dk); free(ct); free(ss);
   return ok ? 0 : 1;
}

int main(int argc, char** argv)
{
   if (argc < 2) { fprintf(stderr, "usage: %s mldsa|slhdsa|kem ...\n", argv[0]); return 2; }
   if (strcmp(argv[1], "mldsa") == 0 && argc == 5)
      return verify("ML-DSA-87", argv[2], argv[3], argv[4]);
   if (strcmp(argv[1], "slhdsa") == 0 && argc == 6)
      return verify(argv[2], argv[3], argv[4], argv[5]);
   if (strcmp(argv[1], "kem") == 0 && argc == 5)
      return kem_decap(argv[2], argv[3], argv[4]);
   fprintf(stderr, "bad arguments\n");
   return 2;
}
