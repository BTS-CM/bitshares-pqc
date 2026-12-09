/* Compare OpenSSL 3.5 seeded keygen output with NIST ACVP expected values.
 * Usage: openssl_pq_kat_probe <alg> <seed-param> <seed-file> <expected-pk> [expected-sk]
 * Build: cc -O2 -o /tmp/openssl_pq_kat_probe openssl_pq_kat_probe.c -lcrypto
 */
#include <openssl/evp.h>
#include <openssl/core_names.h>
#include <openssl/params.h>
#include <openssl/err.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char* read_file(const char* path, size_t* len)
{
   FILE* f = fopen(path, "rb");
   if (!f) { perror(path); return NULL; }
   fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
   unsigned char* buf = malloc(n > 0 ? (size_t)n : 1);
   if (fread(buf, 1, (size_t)n, f) != (size_t)n) { perror("fread"); }
   fclose(f); *len = (size_t)n; return buf;
}

int main(int argc, char** argv)
{
   if (argc < 5) { fprintf(stderr, "usage: %s alg seed-param seed-file expected-pk [expected-sk]\n", argv[0]); return 2; }
   size_t seedlen = 0, pklen = 0, sklen = 0;
   unsigned char* seed = read_file(argv[3], &seedlen);
   unsigned char* epk = read_file(argv[4], &pklen);
   unsigned char* esk = argc > 5 ? read_file(argv[5], &sklen) : NULL;
   if (!seed || !epk) return 2;

   EVP_PKEY_CTX* ctx = EVP_PKEY_CTX_new_from_name(NULL, argv[1], NULL);
   EVP_PKEY* pkey = NULL;
   OSSL_PARAM params[2];
   if (!ctx) { ERR_print_errors_fp(stderr); return 2; }
   if (EVP_PKEY_keygen_init(ctx) != 1) { ERR_print_errors_fp(stderr); return 2; }
   params[0] = OSSL_PARAM_construct_octet_string(argv[2], seed, seedlen);
   params[1] = OSSL_PARAM_construct_end();
   if (EVP_PKEY_CTX_set_params(ctx, params) != 1) { ERR_print_errors_fp(stderr); return 2; }
   if (EVP_PKEY_generate(ctx, &pkey) != 1) { ERR_print_errors_fp(stderr); return 2; }
   EVP_PKEY_CTX_free(ctx);

   unsigned char* pk = malloc(pklen + 64);
   size_t got_pklen = pklen + 64;
   if (EVP_PKEY_get_raw_public_key(pkey, pk, &got_pklen) != 1) { ERR_print_errors_fp(stderr); return 2; }
   printf("%s pk: expected %zu got %zu -> %s\n", argv[1], pklen, got_pklen,
          (pklen == got_pklen && memcmp(pk, epk, pklen) == 0) ? "MATCH" : "DIFF");

   if (esk) {
      unsigned char* sk = malloc(sklen + 64);
      size_t got_sklen = sklen + 64;
      if (EVP_PKEY_get_raw_private_key(pkey, sk, &got_sklen) != 1) { ERR_print_errors_fp(stderr); return 2; }
      printf("%s sk: expected %zu got %zu -> %s\n", argv[1], sklen, got_sklen,
             (sklen == got_sklen && memcmp(sk, esk, sklen) == 0) ? "MATCH" : "DIFF");
      free(sk);
   }
   EVP_PKEY_free(pkey);
   free(seed); free(epk); free(esk); free(pk);
   return 0;
}
