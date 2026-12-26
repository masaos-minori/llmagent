/*
 * launcher_stub.c -- start a program of the module build on the runtime venv.
 *
 * Every program name in <root>/bin is a hard link to this binary. The program
 * name and <root> come only from the path of the executed file. The stub execs
 * <root>/venv/bin/python in isolated mode (-I) with the module directory
 * <root>/modules/current, resolved once, and reads no configuration and no
 * environment variable.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define EXIT_STUB 127

static const char BOOTSTRAP[] =
    "import sys;sys.path.insert(0,sys.argv.pop(1));"
    "from entrypoints.dispatch import launch;sys.exit(launch(sys.argv[1:]))";

static void die(const char *what, const char *path, int error)
{
    fprintf(stderr, "llmagent-stub: %s: %s: %s\n", what, path, strerror(error));
    exit(EXIT_STUB);
}

static void join(char *out, size_t size, const char *root, const char *tail)
{
    int written = snprintf(out, size, "%s/%s", root, tail);

    if (written < 0 || (size_t)written >= size)
        die("path too long", root, ENAMETOOLONG);
}

int main(int argc, char **argv)
{
    char self[PATH_MAX];
    char root[PATH_MAX];
    char python[PATH_MAX];
    char current[PATH_MAX];
    char modules[PATH_MAX];
    struct stat info;
    ssize_t length;
    char **args;
    int i;
    int count = 0;

    length = readlink("/proc/self/exe", self, sizeof(self));
    if (length < 0)
        die("cannot read", "/proc/self/exe", errno);
    if ((size_t)length >= sizeof(self))
        die("path too long", "/proc/self/exe", ENAMETOOLONG);
    self[length] = '\0';

    /* <root>/bin/<name> -> <root> */
    memcpy(root, self, (size_t)length + 1);
    for (i = 0; i < 2; i++) {
        char *slash = strrchr(root, '/');

        if (slash == NULL)
            die("no install root above", self, ENOENT);
        *slash = '\0';
    }

    join(python, sizeof(python), root, "venv/bin/python");
    join(current, sizeof(current), root, "modules/current");
    if (access(python, X_OK) != 0)
        die("interpreter not available", python, errno);
    if (realpath(current, modules) == NULL)
        die("module directory not available", current, errno);
    if (stat(modules, &info) != 0 || !S_ISDIR(info.st_mode))
        die("module directory not available", current, ENOTDIR);

    args = calloc((size_t)argc + 7, sizeof(*args));
    if (args == NULL)
        die("out of memory", self, ENOMEM);
    args[count++] = python;
    args[count++] = "-I";
    args[count++] = "-c";
    args[count++] = (char *)BOOTSTRAP;
    args[count++] = modules;
    args[count++] = self;
    for (i = 1; i < argc; i++)
        args[count++] = argv[i];
    args[count] = NULL;

    execv(python, args);
    die("cannot start the interpreter", python, errno);
    return EXIT_STUB;
}
