#pragma once
#ifdef _WIN32
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stddef.h>
#include <errno.h>
typedef intptr_t ssize_t;
/* POSIX getline semantics for the upstream BVH readers. */
static inline ssize_t getline(char **line, size_t *capacity, FILE *stream)
{
    size_t used = 0;
    int ch;
    if (!line || !capacity || !stream) { errno = EINVAL; return -1; }
    if (!*line) *capacity = 0;
    while ((ch = fgetc(stream)) != EOF) {
        if (used + 1 >= *capacity) {
            size_t next = *capacity ? *capacity * 2 : 256;
            char *replacement = (char *)realloc(*line, next);
            if (!replacement) { errno = ENOMEM; return -1; }
            *line = replacement;
            *capacity = next;
        }
        (*line)[used++] = (char)ch;
        if (ch == '\n') break;
    }
    if (!used) return -1;
    (*line)[used] = '\0';
    return (ssize_t)used;
}
#endif
