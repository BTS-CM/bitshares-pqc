/*
 * backtrace_on_abort.c -- print a stack trace when a process aborts or faults.
 *
 * Use when no debugger is installed. glibc prints "double free or corruption"
 * from malloc_printerr() and then calls abort(); the malloc frames are still on
 * the stack, so the trace below names the caller that passed the bad pointer
 * to free().
 *
 * Build:
 *   cc -shared -fPIC -O1 -g -o /tmp/opencode/bt_on_abort.so \
 *      /workspace/tooling/backtrace_on_abort.c -ldl
 *
 * Run:
 *   LD_PRELOAD=/tmp/opencode/bt_on_abort.so BT_DEPTH=40 ./program args
 *
 * Resolution:
 *   addr2line -f -C -e ./program 0xADDR ...
 */
#define _GNU_SOURCE
#include <execinfo.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void emit_backtrace( int signo )
{
   void* frames[64];
   int depth = 40;
   const char* env = getenv( "BT_DEPTH" );
   if( env ) depth = atoi( env );
   if( depth < 1 ) depth = 1;
   if( depth > 64 ) depth = 64;

   /* async-signal safety: write(2) only */
   char hdr[64];
   int n = snprintf( hdr, sizeof( hdr ), "\n=== BTOA signal %d ===\n", signo );
   if( n > 0 ) { ssize_t w = write( 2, hdr, (size_t)n ); (void)w; }

   int count = backtrace( frames, depth );
   backtrace_symbols_fd( frames, count, 2 );

   n = snprintf( hdr, sizeof( hdr ), "=== end BTOA (%d frames) ===\n", count );
   if( n > 0 ) { ssize_t w = write( 2, hdr, (size_t)n ); (void)w; }
}

static void handler( int signo, siginfo_t* info, void* ctx )
{
   (void)info; (void)ctx;
   emit_backtrace( signo );
   /* restore default and re-raise so the original exit status is preserved */
   struct sigaction sa;
   memset( &sa, 0, sizeof( sa ) );
   sa.sa_handler = SIG_DFL;
   sigemptyset( &sa.sa_mask );
   sigaction( signo, &sa, NULL );
   raise( signo );
}

__attribute__((constructor)) static void install_handlers( void )
{
   struct sigaction sa;
   memset( &sa, 0, sizeof( sa ) );
   sa.sa_sigaction = handler;
   sa.sa_flags = SA_SIGINFO | SA_RESETHAND;
   sigemptyset( &sa.sa_mask );
   sigaction( SIGABRT, &sa, NULL );
   sigaction( SIGSEGV, &sa, NULL );
   sigaction( SIGBUS,  &sa, NULL );
}
