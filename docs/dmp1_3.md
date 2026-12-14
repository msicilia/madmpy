# madmpy API Reference v1.3

Welcome to the `madmpy` API Reference. This documentation provides a comprehensive overview of the available modules, classes, and methods within the library. The `madmpy` library is designed to facilitate the creation, validation, and management of Data Management Plans (DMPs) based on the [RDA-DMP Common Standard](https://www.rd-alliance.org/groups/dmp-common-standards-wg/outputs/). Whether you are integrating DMP functionalities into your system or exploring the different components of a DMP, this reference will help you understand and use the structures and parameters effectively.

!!! note
    Version 1.3 relaxes three rules of 1.2, so every plan valid against 1.2 is valid against 1.3. `DataAccess` admits `restricted`, which replaces `shared`: `shared` is still accepted, but the standard deprecates it and will remove it in its next major version. `Host.url` is optional, for hosts that are not online, such as an external hard drive. `Host.pid_system` takes any string, and `PidSystem` keeps the former list as suggested values.

    As in 1.2, identifier `type` fields are free text with suggested values, except `MetadataIdentifier.type`, which admits only `url` or `other`. The enums in this module are a convenience — `dmp_module.funding_id_type.ROR` works — but they do not restrict what a plan may say.

::: src.madmpy.v1_3.dmp
