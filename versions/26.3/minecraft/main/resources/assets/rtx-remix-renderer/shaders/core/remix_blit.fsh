// SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
// SPDX-License-Identifier: Apache-2.0

#version 330
#extension GL_ARB_separate_shader_objects : require

// Composites the Remix output image over Minecraft's main render target as an
// opaque full-screen triangle (vertex stage: vanilla's, minecraft:core/screenquad
// in 26.3 and minecraft:core/screentriangle in 26.4). The
// interop image holds its top row first, so the GL-convention screen quad
// samples it with the vertical axis flipped.
//
// Zero alpha marks a frame Remix has not written, for example while it compiles
// shaders: the image then still holds the previous host frame, which the present
// copied into it with its alpha cleared. Such texels are discarded, so the main
// render target stays as vanilla drew it.

uniform sampler2D InSampler;

layout(location = 0) in vec2 texCoord;

layout(location = 0) out vec4 fragColor;

void main() {
    vec4 remix = texture(InSampler, vec2(texCoord.x, 1.0 - texCoord.y));
    if (remix.a == 0.0) {
        discard;
    }
    fragColor = vec4(remix.rgb, 1.0);
}
