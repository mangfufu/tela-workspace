# Add verified platform releases only after testing against this Workspace.
# Asset name and SHA-256 from https://github.com/sfumato-ai/tela/releases
CUDA134 = {
    'v0.6.3': {
        'windows': ('tela-windows-x86_64-cu134.zip','c66bb825d6725f7fbb15f4c2f16b22d0a1adbc18f2d5c96681eafb74e1dc0f89'),
        'linux': ('tela-linux-x86_64-cu134.tar.gz','a649931eaaf68bf9c1e70bc02c8d792a72a076d38955d011eb9cdcb58247ca76'),
    },
    'v0.6.1': {
        'windows': ('tela-windows-x86_64-cu134.zip','eaf963b01386ad2d49f3e07035a7bedd369d617e4195a7fb362415fee385b076'),
        'linux': ('tela-linux-x86_64-cu134.tar.gz','f98abb5fc3c8865473b71198e2b5e3337b21c600a2b50ee260498bc363d81b42'),
    },
    'v0.5.26': {
        'windows': ('tela-windows-x86_64-cu134.zip','2c7bd3c4231fe8b67dcc29606f2ab6118b900084d6b5ede31d9263126f03fd8e'),
        'linux': ('tela-linux-x86_64-cu134.tar.gz','72379e49013b21d967f68a9345c20fce5f6837e4ef264fb8cfe7caaa52f07195'),
    },
}

WINDOWS_X64 = {
    'v0.6.3': ('tela-windows-x86_64-cu128.zip','5b15704864bd5cca3443791d7c19a467caf5f11565f57cdd2bdcff25afde68ae'),
    'v0.6.1': ('tela-windows-x86_64-cu128.zip','03174e30bbf4fbf157ab88ae984ef118a860dedfffa8f027107a8287f8ef5776'),
    'v0.5.26': ('tela-windows-x86_64-cu128.zip','f951161e9a1dea9ba27caf9b4a82908fda457a89844a6ff51af9736aeae5a25b'),
    'v0.5.25': (
        'tela-windows-x86_64.zip',
        'd3484530f6e35c2ceb823e038dd98d5b43aadb5c77b068a321f90b4afaf5d292',
    ),
    'v0.5.24': (
        'tela-windows-x86_64.zip',
        '2557e2071f15cd4b0e1dcfe14bc4ec0d6e13e3043b6d9a5dda48baae12d92d47',
    ),
    'v0.5.23': (
        'tela-windows-x86_64.zip',
        'd80e745293950080f81729f4c6e7c6f33046633016e08e7a13fc7e7b428cfce2',
    ),
}

LINUX_X64 = {
    'v0.6.3': ('tela-linux-x86_64-cu128.tar.gz','d96497dcbb8c9d11392de5737e4914a652366796f8f5e2db6816a799f9eef363'),
    'v0.6.1': ('tela-linux-x86_64-cu128.tar.gz','265fb60569fff1948731a032e005fd6744498f740cf517f0d237d2cab4b0be03'),
    'v0.5.26': ('tela-linux-x86_64-cu128.tar.gz','45df100348c17cee1694fc9aae578643d15cd3c862dc28ba13f40101ecb194cb'),
    'v0.5.25': (
        'tela-linux-x86_64-cu128.tar.gz',
        '5a637c0274550dbd05b4815f882a1ee868700a0629ec0570342f71ca720c411b',
    ),
}
